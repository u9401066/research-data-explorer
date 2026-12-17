from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_codex_skill_documents_rde_mcp_and_phase4_contract() -> None:
    skill = (ROOT / ".codex" / "skills" / "eda-workflow" / "SKILL.md").read_text(encoding="utf-8")

    assert "[mcp_servers.research-data-explorer]" in skill
    assert "scripts/configure_codex_mcp.py --apply" in skill
    assert "propose_analysis_plan(confirm=false)" in skill
    assert "propose_analysis_plan(confirm=true)" in skill
    assert skill.index("propose_analysis_plan(confirm=false)") < skill.index(
        "propose_analysis_plan(confirm=true)"
    )
    assert "propose_analysis_plan()\n" not in skill


def test_configure_codex_mcp_updates_config_without_duplicate_sections(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text(
        "\n".join(
            [
                'model = "gpt-5.5"',
                "",
                "[mcp_servers.research-data-explorer]",
                'command = "old"',
                "",
                "[mcp_servers.research-data-explorer.env]",
                'RDE_WORKSPACE = "old"',
                "",
                "[mcp_servers.other]",
                'command = "keep"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    repo_root = tmp_path / "repo"
    repo_root.mkdir()

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "configure_codex_mcp.py"),
            "--apply",
            "--config",
            str(config),
            "--repo-root",
            str(repo_root),
            "--uv-command",
            "uv",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    text = config.read_text(encoding="utf-8")
    assert "Codex RDE MCP config updated" in result.stdout
    assert text.count("[mcp_servers.research-data-explorer]") == 1
    assert text.count("[mcp_servers.research-data-explorer.env]") == 1
    assert "[mcp_servers.other]" in text
    assert 'args = ["run", "--directory"' in text
    assert f'"{repo_root}"'.replace("\\", "\\\\") in text


def test_codex_rde_smoke_can_list_mcp_tools() -> None:
    env = os.environ.copy()
    env["RDE_WORKSPACE"] = str(ROOT)
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "codex_rde_smoke.py"),
            "--list-tools-only",
        ],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )

    from rde.interface.mcp.contracts import CONTRACTS

    assert f"tools={len(CONTRACTS)}" in result.stdout
    assert "init_project" in result.stdout
    assert "propose_analysis_plan" in result.stdout


def test_codex_rde_smoke_runs_quick_explore_report(tmp_path: Path) -> None:
    env = os.environ.copy()
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "codex_rde_smoke.py"),
            "--workspace",
            str(tmp_path),
        ],
        cwd=ROOT,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )

    assert "workflow=ok" in result.stdout
    reports = list(
        tmp_path.glob("data/projects/*/artifacts/phase_10_report_assembly/eda_report.md")
    )
    assert reports
    assert "Quick Explore -- Not Audited" in reports[-1].read_text(encoding="utf-8")


def test_smoke_rejects_wire_errors_and_wrong_identities_without_reading_display_text():
    from types import SimpleNamespace

    import pytest

    from rde.interface.mcp.results import RdeResult, ResultContext
    from rde.interface.mcp.result_reader import intake_dataset_id, read_tool_result

    result = RdeResult(
        tool="run_intake",
        status="ok",
        message="Display text includes failed: and a different dataset ID",
        context=ResultContext(project_id="project", dataset_ids=["input"]),
        data={"dataset_id": "input"},
    )

    def validate(**patch):
        return read_tool_result(
            "run_intake",
            SimpleNamespace(is_error=False, structured_content={**result.model_dump(), **patch}),
        )

    assert intake_dataset_id(validate(), "project") == "input"
    with pytest.raises(RuntimeError, match="wrong project"):
        intake_dataset_id(validate(), "other")
    with pytest.raises(RuntimeError, match="dataset"):
        intake_dataset_id(validate(data={"dataset_id": "other"}), "project")
    with pytest.raises(RuntimeError, match="mismatched"):
        validate(tool="init_project")
    with pytest.raises(RuntimeError, match="MCP_ERROR"):
        validate(status="error", message="OK")
    with pytest.raises(RuntimeError, match="rejected"):
        read_tool_result("align_concept", SimpleNamespace(is_error=True, structured_content=None))
    with pytest.raises(RuntimeError, match="missing"):
        read_tool_result("run_intake", SimpleNamespace(is_error=False, structured_content={}))


def test_smoke_rejects_changed_report(tmp_path):
    import pytest

    from rde.interface.mcp.results import RdeResult, ResultContext, artifact_reference
    from rde.interface.mcp.result_reader import verified_report_path
    from types import SimpleNamespace

    root = tmp_path / "data/projects/current"
    relative = "artifacts/phase_10_report_assembly/eda_report.md"
    report = root / relative
    report.parent.mkdir(parents=True)
    report.write_bytes(b"v1")
    result = RdeResult(
        tool="assemble_report",
        status="ok",
        message="OK",
        context=ResultContext(project_id="p", project_root=str(root)),
        artifacts=[artifact_reference(SimpleNamespace(id="p"), relative, report)],
    )
    assert verified_report_path(tmp_path, "p", result) == report
    report.write_bytes(b"v2")
    with pytest.raises(RuntimeError, match="changed"):
        verified_report_path(tmp_path, "p", result)


def test_clinical_stdio_smoke_verifies_synthetic_report_and_restart(tmp_path):
    """Use the existing Gaussian fixture and public MCP harness end to end."""
    import hashlib
    import json

    from test_regression_models import source, study

    data = tmp_path / "synthetic.csv"
    source("gaussian").to_csv(data, index=False)
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(study().to_dict()), encoding="utf-8")
    workspace = tmp_path / "run"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/smoke_clinical_mcp.py"),
            "--source",
            str(data),
            "--source-sha256",
            hashlib.sha256(data.read_bytes()).hexdigest(),
            "--spec",
            str(spec),
            "--workspace",
            str(workspace),
            "--name",
            "synthetic-regression",
        ],
        cwd=ROOT,
        check=True,
        timeout=180,
    )
    verified = json.loads((workspace / "verification.json").read_text(encoding="utf-8"))
    assert verified["n"] == 480
    assert verified["checked_artifacts"] > 1
    assert verified["restart_reuse"] == "verified without numerical or artifact changes"
