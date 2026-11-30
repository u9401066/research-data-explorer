"""H-010: audit log changes stay detectable after a restart."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import pytest

from rde.application import log_chain
from rde.application.decision_logger import DecisionLogger


def _record(artifacts: Path, action: str, result: str = "p=0.40") -> None:
    DecisionLogger(artifacts).log_decision("phase_08", action, "tool", {}, "why", result)


def _record_many(arguments: tuple[str, int]) -> None:
    artifacts, worker = arguments
    for index in range(10):
        _record(Path(artifacts), f"{worker}-{index}")


@pytest.fixture
def log(tmp_path: Path) -> Path:
    for index in range(3):
        _record(tmp_path, f"a{index}")
    return next(tmp_path.rglob("decision_log.jsonl"))


def _status(tmp_path: Path) -> str:
    """Check with a new logger, as happens after a restart."""
    logger = DecisionLogger(tmp_path)
    logger.snapshot_line_counts()
    status, _ = logger.integrity_status()
    assert logger.verify_append_only()[0] is (status != "failed")
    return status


def _edit(position: int):
    def apply(lines: list[bytes]) -> list[bytes]:
        lines[position] = lines[position].replace(b"p=0.40", b"p=0.01")
        return lines

    return apply


TAMPERING = {
    "edit_first": _edit(0),
    "edit_last": _edit(-1),
    "truncate": lambda lines: lines[:1],
    "empty": lambda lines: [],
    "delete_middle": lambda lines: [lines[0], lines[2]],
    "reorder": lambda lines: [lines[1], lines[0], lines[2]],
    "unlinked_line": lambda lines: [*lines, b'{"action": "inserted"}\n'],
    "torn_line": lambda lines: [*lines, b'{"action": "cut off'],
}


def test_untouched_log_is_verified_and_keeps_its_fields(tmp_path: Path, log: Path) -> None:
    assert _status(tmp_path) == "verified"
    entries = DecisionLogger(tmp_path).read_decisions()
    assert [entry["action"] for entry in entries] == ["a0", "a1", "a2"]
    assert [entry["integrity"]["sequence"] for entry in entries] == [1, 2, 3]


@pytest.mark.parametrize("change", TAMPERING.values(), ids=TAMPERING)
def test_tampering_is_found_after_restart_and_not_hidden_by_new_entries(
    tmp_path: Path, log: Path, change
) -> None:
    log.write_bytes(b"".join(change(log.read_bytes().splitlines(True))))
    assert _status(tmp_path) == "failed"
    for index in range(4):
        _record(tmp_path, f"later{index}")
        assert _status(tmp_path) == "failed"


@pytest.mark.parametrize("damage", ["missing", "unreadable"])
def test_lost_head_is_not_silently_rebuilt(tmp_path: Path, log: Path, damage: str) -> None:
    head = log_chain.head_path(log)
    if damage == "missing":
        head.unlink()
    else:
        head.write_text("{", encoding="utf-8")
    assert _status(tmp_path) == "failed"
    _record(tmp_path, "later")
    assert _status(tmp_path) == "failed"


def test_interruption_before_the_head_update_recovers(tmp_path: Path, log: Path) -> None:
    head = log_chain.head_path(log)
    earlier = head.read_bytes()
    _record(tmp_path, "a3")
    head.write_bytes(earlier)
    assert _status(tmp_path) == "verified"
    _record(tmp_path, "a4")
    assert _status(tmp_path) == "verified"
    assert json.loads(head.read_text(encoding="utf-8"))["count"] == 5


def test_interruption_during_the_first_append_recovers(tmp_path: Path) -> None:
    _record(tmp_path, "a0")
    log = next(tmp_path.rglob("decision_log.jsonl"))
    log.write_bytes(b"")
    log_chain._write_head(log, 0, log_chain._GENESIS)
    assert _status(tmp_path) == "verified"
    _record(tmp_path, "a0")
    assert _status(tmp_path) == "verified"


@pytest.mark.parametrize("ending", ["\n", "\r\n", ""])
def test_legacy_lines_are_preserved_but_never_reported_as_verified(
    tmp_path: Path, ending: str
) -> None:
    log = tmp_path / "phase_08_execute_exploration" / "decision_log.jsonl"
    log.parent.mkdir()
    legacy = ('{"action": "old", "result_summary": "p=0.40"}' + ending).encode()
    log.write_bytes(legacy)
    assert _status(tmp_path) == "legacy_unverified"

    _record(tmp_path, "new")
    assert log.read_bytes().startswith(legacy)
    assert len(DecisionLogger(tmp_path).read_decisions()) == 2
    assert _status(tmp_path) == "legacy_unverified"

    log.write_bytes(log.read_bytes().replace(b"p=0.40", b"p=0.01", 1))
    assert _status(tmp_path) == "failed"


def test_concurrent_processes_keep_one_chain(tmp_path: Path) -> None:
    jobs = [(str(tmp_path), worker) for worker in range(4)]
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        list(pool.map(_record_many, jobs))
    assert DecisionLogger(tmp_path).decision_count == 40
    assert _status(tmp_path) == "verified"


def test_deviation_log_is_chained(tmp_path: Path) -> None:
    logger = DecisionLogger(tmp_path)
    logger.log_deviation("phase_08", "planned", "actual", "reason", "impact")
    assert _status(tmp_path) == "verified"
    log = next(tmp_path.rglob("deviation_log.jsonl"))
    log.write_bytes(log.read_bytes().replace(b"reason", b"edited", 1))
    assert _status(tmp_path) == "failed"


def test_checking_never_sees_half_of_a_normal_append(tmp_path: Path, monkeypatch) -> None:
    log = tmp_path / "log.jsonl"
    log_chain.append(log, {"n": 1})
    read_lines = log_chain._lines
    writers: list[threading.Thread] = []

    def read_then_write(path: Path) -> list[bytes]:
        lines = read_lines(path)
        if not writers:
            writers.append(threading.Thread(target=log_chain.append, args=(log, {"n": 2})))
            writers[0].start()
            writers[0].join(timeout=0.5)
            assert writers[0].is_alive(), "the writer must wait for the check"
        return lines

    monkeypatch.setattr(log_chain, "_lines", read_then_write)
    assert log_chain.inspect(log).status == "verified"
    writers[0].join(timeout=10)
    state = log_chain.inspect(log)
    assert (state.status, state.count) == ("verified", 2)


def test_a_torn_first_entry_is_not_mistaken_for_a_legacy_line(tmp_path: Path) -> None:
    log = tmp_path / "log.jsonl"
    log_chain._write_head(log, 0, log_chain._GENESIS)
    log.write_bytes(b'{"n": 1, "integ')
    assert log_chain.inspect(log).status == "failed"
    log_chain.append(log, {"n": 2})
    assert log_chain.inspect(log).status == "failed"


def test_checking_a_missing_log_creates_nothing(tmp_path: Path) -> None:
    assert log_chain.inspect(tmp_path / "log.jsonl").status == "empty"
    assert list(tmp_path.iterdir()) == []


def test_a_copied_log_always_has_its_matching_head(tmp_path: Path, monkeypatch) -> None:
    log, copied = tmp_path / "log.jsonl", tmp_path / "handoff"
    copied.mkdir()
    assert log_chain.copy_snapshot(log, copied) == []
    log_chain.append(log, {"n": 1})
    copy = log_chain.shutil.copy2
    writers: list[threading.Thread] = []

    def copy_then_write(source: Path, target: Path) -> None:
        copy(source, target)
        if not writers:
            writers.append(threading.Thread(target=log_chain.append, args=(log, {"n": 2})))
            writers[0].start()
            writers[0].join(timeout=0.5)

    monkeypatch.setattr(log_chain.shutil, "copy2", copy_then_write)
    assert log_chain.copy_snapshot(log, copied) == ["log.jsonl", "log.head.json"]
    writers[0].join(timeout=10)
    assert log_chain.inspect(copied / "log.jsonl").status == "verified"
    assert log_chain.inspect(log).count == 2
