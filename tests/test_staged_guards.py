"""Exercise the real hook against an isolated index without any clinical data."""

import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[1] / ".githooks"


@pytest.fixture
def staged(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(key, raising=False)
    subprocess.run(["git", "init", "-q", "-b", "feature/check"], check=True)
    (tmp_path / ".githooks").symlink_to(HOOK, target_is_directory=True)
    (tmp_path / "scripts").symlink_to(HOOK.parent / "scripts", target_is_directory=True)

    def stage(name, text):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")
        subprocess.run(["git", "add", "--", name], check=True)
        path.write_text("clean", encoding="utf-8")

    return stage


def run_hook():
    return subprocess.run(["bash", ".githooks/pre-commit"], capture_output=True, text=True)


@pytest.mark.parametrize(
    "name, content, reason",
    [
        ("note.md", "synthetic@example.invalid", "potential PII"),
        ("final_report.md", "password=synth", "sensitive report"),
        ("data/projects/p/artifacts/phase_01_data_intake/intake_report.json", "{}", "Phase 0"),
    ],
)
def test_guard_rejects_staged_violation_despite_clean_worktree(staged, name, content, reason):
    staged(name, content)
    result = run_hook()
    assert result.returncode and reason in result.stderr


def test_guard_blocks_log_deletion(staged):
    staged("decision_log.jsonl", '{"event": "synthetic"}\n')
    assert run_hook().returncode == 0
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "test: baseline",
        ],
        check=True,
    )
    subprocess.run(["git", "rm", "--cached", "decision_log.jsonl"], check=True)
    assert "Append-only" in run_hook().stderr
