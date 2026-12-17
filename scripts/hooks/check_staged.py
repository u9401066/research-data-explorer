"""Apply RDE guards to staged snapshots only, including log deletions."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from artifact_gate import check_project
from check_log_integrity import check_append_only
from check_release_consistency import find_blocked_staged_files
from pii_scan import scan_file
import report_sanitize


def paths(*args: str) -> list[Path]:
    raw = subprocess.check_output(["git", *args, "-z"])
    return [Path(os.fsdecode(name)) for name in raw.split(b"\0") if name]


def check_index(root: Path) -> None:
    projects = set()
    for path in paths("diff", "--cached", "--no-renames", "--name-only"):
        if find_blocked_staged_files([path.as_posix()]) and paths(
            "ls-files", "--cached", "--", str(path)
        ):
            raise SystemExit("Internal dataset must stay local")
        if path.name in {"decision_log.jsonl", "deviation_log.jsonl"} and not check_append_only(
            str(path)
        ):
            raise SystemExit("Append-only log changed")
        if path.parts[:2] == ("data", "projects") and len(path.parts) >= 4:
            projects.add(Path(*path.parts[:3]))
        if path.parts[0] in {".github", "vendor", "node_modules"} or path == Path(
            "vscode-extension/package-lock.json"
        ):
            continue
        if path.suffix not in {".md", ".json", ".csv", ".html"}:
            continue
        if not paths("ls-files", "--cached", "--", str(path)):
            continue
        snapshot = root / path
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(subprocess.check_output(["git", "show", f":{path.as_posix()}"]))
        if scan_file(str(snapshot)):
            raise SystemExit(f"Review potential PII in {path}")
        if path.stem in {"eda_report", "final_report", "results_summary"}:
            if report_sanitize.check_report(str(snapshot)):
                raise SystemExit(f"Review sensitive report content in {path}")
    for project in projects:
        # The artifact gate checks the presence of files within touched projects.
        for path in paths("ls-files", "--cached", "--", str(project)):
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).touch()
        issues = check_project(root / project)
        if issues:
            raise SystemExit("\n".join(issues[:5]))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        check_index(Path(folder))
