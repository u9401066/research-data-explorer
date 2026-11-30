"""Hash chain for the append-only audit logs (H-010).

Each new JSONL line records its position and the digest of everything before
it. A separate head file records the latest digest, so edits, reordering and
truncation stay detectable after a restart.

Lines written before this format form a legacy prefix. The first chained line
binds their current bytes; it cannot show what happened to them earlier.

The chain has no secret key. Someone able to rewrite both the log and its head
can rebuild them, so protection from a file owner needs an external copy of the head.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CHAIN_VERSION = "rde-log-chain-v1"
_GENESIS = hashlib.sha256(CHAIN_VERSION.encode()).hexdigest()
# Never equals a real digest: a log without a trusted head must keep failing.
_UNTRUSTED = "0" * 64


@dataclass(frozen=True)
class ChainState:
    """Result of checking one log. Count and digest are where the next entry links."""

    status: str  # empty | verified | legacy_unverified | failed
    message: str
    count: int
    digest: str


def head_path(log: Path) -> Path:
    return log.with_name(f"{log.stem}.head.json")


def _extend(digest: str, line: bytes) -> str:
    return hashlib.sha256(digest.encode() + b"\n" + line).hexdigest()


def _lines(log: Path) -> list[bytes]:
    if not log.exists():
        return []
    lines = log.read_bytes().split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return [line.rstrip(b"\r") for line in lines]


def _link(line: bytes) -> Any:
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    return entry.get("integrity") if isinstance(entry, dict) else None


def _read_head(log: Path) -> tuple[int, str] | None:
    """Return the trusted head, or None when it is missing or unreadable."""
    try:
        head = json.loads(head_path(log).read_text(encoding="utf-8"))
        count, digest = head["count"], head["sha256"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if head.get("version") != CHAIN_VERSION or type(count) is not int or count < 0:
        return None
    return (count, digest) if isinstance(digest, str) else None


def _write_head(log: Path, count: int, digest: str) -> None:
    path = head_path(log)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    payload = {"version": CHAIN_VERSION, "log": log.name, "count": count, "sha256": digest}
    try:
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(payload, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def inspect(log: Path) -> ChainState:
    """Check one log against its chain and its head, without racing a writer."""
    if not log.exists() and not head_path(log).exists():
        return _inspect(log)
    try:
        lock = _locked(log)
        lock.__enter__()
    except OSError:
        # A read-only copy, such as an archive, has no lock file to open.
        return _inspect(log)
    try:
        return _inspect(log)
    finally:
        lock.__exit__(None, None, None)


def copy_snapshot(log: Path, directory: Path) -> list[str]:
    """Copy a log with its matching head, and return the copied names."""
    if not log.exists():
        return []
    with _locked(log):
        sources = [path for path in (log, head_path(log)) if path.exists()]
        for source in sources:
            shutil.copy2(source, directory / source.name)
    return [source.name for source in sources]


def _inspect(log: Path) -> ChainState:
    """Check one log. The caller holds the lock if a writer may be active."""
    lines = _lines(log)
    head = _read_head(log)
    anchor = head or (len(lines), _UNTRUSTED)

    def failed(reason: str) -> ChainState:
        return ChainState("failed", f"{log.name}: {reason}", *anchor)

    if head is None and head_path(log).exists():
        return failed("head file is unreadable")
    if head and len(lines) < head[0]:
        return failed(f"shrank: {head[0]} → {len(lines)}")

    digest, legacy, chained = _GENESIS, 0, False
    if head and head[0] == 0 and head[1] != digest:
        return failed("head digest does not match the log")
    for number, line in enumerate(lines, 1):
        link = _link(line)
        if link is not None:
            chained = True
            expected = {"version": CHAIN_VERSION, "sequence": number, "previous_sha256": digest}
            if link != expected:
                return failed(f"chain is broken at line {number}")
        elif chained or (head and number > head[0]):
            # Only lines the head already covers can predate the chain. A later
            # one is a torn or unlinked write.
            return failed(f"line {number} is not part of the chain")
        else:
            legacy += 1
        digest = _extend(digest, line)
        if head and number == head[0] and digest != head[1]:
            return failed(f"head digest does not match line {number}")

    if chained and head is None:
        return failed("head file is missing")
    if not lines:
        return ChainState("empty", f"{log.name}: no entries", 0, digest)
    if legacy:
        return ChainState(
            "legacy_unverified",
            f"{log.name}: first {legacy} line(s) predate the hash chain; "
            "their earlier history cannot be verified",
            len(lines),
            digest,
        )
    return ChainState("verified", f"{log.name}: {len(lines)} line(s) verified", len(lines), digest)


@contextmanager
def _locked(log: Path) -> Iterator[None]:
    """Serialize writers across processes on Windows and POSIX."""
    with open(log.with_name(f".{log.name}.lock"), "a+b") as file:
        if os.name == "nt":
            import msvcrt

            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(file.fileno(), fcntl.LOCK_UN)


def append(log: Path, entry: dict[str, Any]) -> ChainState:
    """Append one linked entry and return the state found before writing.

    After a failed check the entry is still recorded, but it links to the last
    trusted head and the head stays put. Later writes cannot hide the damage.
    """
    log.parent.mkdir(parents=True, exist_ok=True)
    with _locked(log):
        state = _inspect(log)
        trusted = state.status != "failed"
        if trusted:
            # Written first, so an interruption leaves either the old head or
            # a valid log that extends past it.
            _write_head(log, state.count, state.digest)
        link = {
            "version": CHAIN_VERSION,
            "sequence": state.count + 1,
            "previous_sha256": state.digest,
        }
        line = json.dumps({**entry, "integrity": link}, ensure_ascii=True, default=str).encode()
        existing = log.read_bytes() if log.exists() else b""
        separator = b"\n" if existing and not existing.endswith(b"\n") else b""
        with open(log, "ab") as file:
            file.write(separator + line + b"\n")
            file.flush()
            os.fsync(file.fileno())
        if trusted:
            _write_head(log, state.count + 1, _extend(state.digest, line))
    return state
