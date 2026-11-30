"""Gates that keep the approved plan, engine and PII decisions auditable."""

import asyncio
import json
import re
from pathlib import Path

import httpx
import pandas as pd
import pytest
import yaml

from rde.application.pipeline import PipelinePhase
from rde.application.session import get_session
from rde.infrastructure.adapters.analysis_delegator import AnalysisDelegator
from rde.infrastructure.persistence.artifact_store import ArtifactStore
from rde.interface.mcp import research_execution
from rde.interface.mcp.server import create_server
from test_advanced_study_publication import call, setup
from test_pipeline_integration import FIXTURE_CSV

REASON = "Approved by the study data steward"
ROOT = Path(__file__).resolve().parent.parent
AGENT_GUIDES = (
    "AGENTS.md",
    "vscode-extension/AGENTS.md",
    ".github/copilot-instructions.md",
    "vscode-extension/copilot-instructions.md",
)


# ── Engine ───────────────────────────────────────────────────────────


def _frame() -> tuple[pd.DataFrame, dict]:
    frame = pd.DataFrame({"y": [0, 1] * 20, "x": [float(i % 7) for i in range(40)]})
    return frame, {"target": "y", "covariates": ["x"], "variables": ["y", "x"]}


def _fail(*_args):
    request = httpx.Request("POST", "http://localhost:8003/analyze")
    httpx.Response(500, request=request).raise_for_status()


def _must_not_run(*_args):
    raise AssertionError("this engine must not run")


def test_local_plan_never_uses_automl(monkeypatch):
    delegator = AnalysisDelegator()
    delegator._automl_available = True
    monkeypatch.setattr(delegator, "_run_automl", _must_not_run)
    result = delegator.run_analysis(*_frame_args("logistic_regression"), engine="local")
    assert result["source"] != "automl-stat-mcp"
    assert result["delegation"]["preferred_engine"] == "local"


@pytest.mark.parametrize("available", [True, False])
def test_automl_plan_never_falls_back(monkeypatch, available):
    delegator = AnalysisDelegator()
    delegator._automl_available = available
    monkeypatch.setattr(delegator, "_run_automl", _fail)
    monkeypatch.setattr(delegator, "_run_local", _must_not_run)
    result = delegator.run_analysis(*_frame_args("logistic_regression"), engine="automl-stat-mcp")
    assert result["source"] == "engine-gate"
    assert "No other engine was used" in result["result"]["error"]
    assert result["delegation"]["status"] == ("failed" if available else "unavailable")


def test_unknown_planned_engine_is_rejected():
    with pytest.raises(ValueError, match="Unknown analysis engine"):
        AnalysisDelegator().run_analysis(*_frame_args("logistic_regression"), engine="other")


def _frame_args(method):
    frame, config = _frame()
    return frame, method, config


def _lock_engine(project, engine):
    path = ArtifactStore(project.artifacts_dir).get_path(
        PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml"
    )
    plan = yaml.safe_load(path.read_text(encoding="utf-8"))
    path.write_text(yaml.safe_dump({**plan, "analysis_engine": engine}), encoding="utf-8")


def test_changing_a_locked_engine_requires_a_recorded_deviation(tmp_path, monkeypatch):
    import rde.infrastructure.adapters as adapters

    project, _, _, args = setup(tmp_path, monkeypatch, "logistic_regression")
    _lock_engine(project, "automl-stat-mcp")
    engine = adapters.get_analysis_delegator()
    engine._automl_available = True
    monkeypatch.setattr(engine, "_run_automl", _fail)
    phase = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
    logger = get_session().get_logger(project.id)

    stopped = call("run_advanced_analysis", args, error=True)
    assert "No other engine was used" in stopped
    assert not list(phase.glob("advanced_study_*.json"))
    assert logger.read_decisions()[-1]["action"] == "run_advanced_analysis_failed"
    blank = call("run_advanced_analysis", {**args, "engine_deviation_reason": " "}, error=True)
    assert "❌" in blank
    before = len(logger.read_deviations())

    text = call("run_advanced_analysis", {**args, "engine_deviation_reason": REASON})
    assert "引擎偏離" in text
    added = logger.read_deviations()[before:]
    assert [entry["reason"] for entry in added].count(REASON) == 1
    assert logger.read_decisions()[-1]["parameters"]["delegation"]["status"] == "deviated"


def test_engine_deviation_is_refused_when_the_plan_is_already_local(tmp_path, monkeypatch):
    project, _, _, args = setup(tmp_path, monkeypatch, "logistic_regression")
    _lock_engine(project, "local")
    text = call("run_advanced_analysis", {**args, "engine_deviation_reason": REASON}, error=True)
    assert "❌" in text
    assert get_session().get_logger(project.id).read_deviations() == []


def test_plans_bound_before_engines_were_recorded_can_be_registered_again(monkeypatch, tmp_path):
    key = research_execution.REQUIRED_BINDING
    previous = {"alpha": 0.05, "created_at": "earlier", key: {"id": "binding"}}
    path = tmp_path / "plan.yaml"
    path.touch()
    monkeypatch.setattr(research_execution, "_plan_path", lambda _project: path)
    monkeypatch.setattr(research_execution, "_plan_document", lambda _project: previous)

    again = {"alpha": 0.05, "created_at": "now", "analysis_engine": "local"}
    preserved = research_execution.preserve_execution_binding(None, again)
    assert preserved[key] == previous[key]
    assert "analysis_engine" not in preserved

    previous["analysis_engine"] = "automl-stat-mcp"
    with pytest.raises(ValueError, match="IMMUTABLE_RECORD"):
        research_execution.preserve_execution_binding(None, again)


# ── Plan expansion ───────────────────────────────────────────────────


def _ready_to_register(tmp_path, frame, group, outcome, analyses):
    raw = tmp_path / "raw"
    raw.mkdir()
    frame.to_csv(raw / "study.csv", index=False)
    question = f"Does {outcome} differ by {group}?"
    call("init_project", {"name": "gates", "data_dir": str(raw), "research_question": question})
    project = get_session().get_project()
    call("run_intake", {"directory": str(raw), "project_id": project.id})
    dataset_id = project.dataset_ids[-1]
    call("build_schema", {"dataset_id": dataset_id, "project_id": project.id})
    call(
        "align_concept",
        {
            "project_id": project.id,
            "research_question": question,
            "variable_roles": {"outcome": [outcome], "group": group},
            "confirm": True,
        },
    )
    proposal = {"project_id": project.id, "dataset_id": dataset_id}
    call("propose_analysis_plan", {**proposal, "max_analyses": 4, "confirm": False})
    call("propose_analysis_plan", {**proposal, "confirm": True})
    return project, {"project_id": project.id, "analyses": analyses, "confirm": True}


def _expandable(tmp_path):
    """A plan whose review passes only after more analyses are added."""
    analyses = [
        {"type": kind, "variables": variables, "rationale": "Requested by the user"}
        for kind, variables in (
            ("generate_table_one", ["species", "sepal_length", "petal_length"]),
            ("compare_groups", ["species", "petal_length"]),
            ("descriptive", ["petal_length"]),
            ("visualization", ["species", "petal_length"]),
        )
    ]
    return _ready_to_register(
        tmp_path, pd.read_csv(FIXTURE_CSV), "species", "petal_length", analyses
    )


def _plan(project):
    return ArtifactStore(project.artifacts_dir).load(
        PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml"
    )


def test_added_analyses_are_locked_only_after_confirmation(tmp_path, monkeypatch):
    monkeypatch.setenv("RDE_WORKSPACE", str(tmp_path / "workspace"))
    project, args = _expandable(tmp_path)
    pipeline = get_session().get_pipeline(project.id)

    first = call("register_analysis_plan", args, error=True)
    digest = re.search(r"expansion_sha256: ([0-9a-f]{64})", first).group(1)
    for changed in (
        {"expected_expansion_sha256": "0" * 64},
        {"expected_expansion_sha256": digest, "alpha": 0.01},
        {"expected_expansion_sha256": digest, "analysis_engine": "automl-stat-mcp"},
    ):
        assert "尚未鎖定" in call("register_analysis_plan", {**args, **changed}, error=True)
        assert not pipeline.plan_locked
        assert not _plan(project)

    call("register_analysis_plan", {**args, "expected_expansion_sha256": digest})
    plan = _plan(project)
    assert pipeline.plan_locked
    assert plan["methodology_expansion"]["confirmed_sha256"] == digest
    assert plan["methodology_expansion"]["added"]
    assert len(plan["analyses"]) > len(args["analyses"])
    assert plan["analysis_engine"] == "local"


def test_a_stale_confirmation_or_unknown_engine_does_not_lock(tmp_path, monkeypatch):
    monkeypatch.setenv("RDE_WORKSPACE", str(tmp_path / "workspace"))
    project, args = _expandable(tmp_path)
    for changed in (
        {"allow_methodology_override": True, "expected_expansion_sha256": "0" * 64},
        {"allow_methodology_override": True, "analysis_engine": "other"},
    ):
        assert "❌" in call("register_analysis_plan", {**args, **changed}, error=True)
        assert not get_session().get_pipeline(project.id).plan_locked


def test_a_plan_that_still_fails_review_after_expansion_is_not_locked(tmp_path, monkeypatch):
    monkeypatch.setenv("RDE_WORKSPACE", str(tmp_path / "workspace"))
    frame = pd.DataFrame({"arm": ["a", "b"] * 20, "score": [float(i % 9) for i in range(40)]})
    analyses = [{"type": "analyze_variable", "variables": ["score"], "rationale": "Describe"}]
    project, args = _ready_to_register(tmp_path, frame, "arm", "score", analyses)
    text = call("register_analysis_plan", args, error=True)
    assert "方法學審查未通過" in text
    assert "expansion_sha256" not in text
    assert not get_session().get_pipeline(project.id).plan_locked


# ── PII release ──────────────────────────────────────────────────────


def _pii_project(tmp_path, monkeypatch):
    monkeypatch.setenv("RDE_WORKSPACE", str(tmp_path / "workspace"))
    raw = tmp_path / "raw"
    raw.mkdir()
    path = raw / "people.csv"
    pd.DataFrame({"patient_name": [f"Person {i}" for i in range(12)], "score": range(12)}).to_csv(
        path, index=False
    )
    call("init_project", {"name": "pii", "data_dir": str(raw), "research_question": "Scores?"})
    project = get_session().get_project()
    log = project.artifacts_dir / PipelinePhase.DATA_INTAKE.value / "pii_release_log.jsonl"
    intake = {"directory": str(raw), "project_id": project.id, "allow_pii": True}
    load = {"file_path": str(path), "allow_pii": True}
    return project, log, {"run_intake": intake, "load_dataset": load}


@pytest.mark.parametrize("tool", ["run_intake", "load_dataset"])
def test_pii_release_needs_a_reason_and_is_recorded_before_loading(tmp_path, monkeypatch, tool):
    project, log, calls = _pii_project(tmp_path, monkeypatch)
    before = set(get_session().list_datasets())
    for reason in ({}, {"pii_release_reason": "  "}):
        assert "pii_release_reason" in call(tool, {**calls[tool], **reason}, error=True)
    assert set(get_session().list_datasets()) == before
    assert not log.exists()

    response = asyncio.run(
        create_server().call_tool(tool, {**calls[tool], "pii_release_reason": REASON})
    )
    assert not response.is_error
    logger = get_session().get_logger(project.id)
    (entry,) = logger.read_pii_releases()
    assert (entry["tool"], entry["columns"], entry["reason"]) == (tool, ["patient_name"], REASON)
    assert len(entry["source"]["sha256"]) == 64
    assert "Person 1" not in log.read_text(encoding="utf-8")
    assert len(set(get_session().list_datasets()) - before) == 1
    # A release is not Phase 8 evidence.
    assert logger.read_decisions() == []
    assert logger.integrity_status()[0] == "verified"
    if tool == "run_intake":
        report = ArtifactStore(project.artifacts_dir).load(
            PipelinePhase.DATA_INTAKE, "intake_report.json"
        )
        assert report["pii_release"]["reason"] == REASON


def test_a_damaged_release_log_blocks_loading_and_fails_the_audit(tmp_path, monkeypatch):
    project, log, calls = _pii_project(tmp_path, monkeypatch)
    release = {**calls["run_intake"], "pii_release_reason": REASON}
    assert not asyncio.run(create_server().call_tool("run_intake", release)).is_error
    entry = json.loads(log.read_text(encoding="utf-8"))
    log.write_text(json.dumps({**entry, "reason": "changed"}) + "\n", encoding="utf-8")

    before = set(get_session().list_datasets())
    assert "已停止載入" in call("run_intake", release, error=True)
    assert set(get_session().list_datasets()) == before
    logger = get_session().get_logger(project.id)
    assert logger.integrity_status()[0] == "failed"
    assert "日誌完整性驗證失敗" in call(
        "verify_audit_trail", {"project_id": project.id}, error=True
    )


def test_audit_reports_a_release_that_was_never_recorded(tmp_path, monkeypatch):
    project, _, _ = _pii_project(tmp_path, monkeypatch)
    ArtifactStore(project.artifacts_dir).save(
        PipelinePhase.DATA_INTAKE, "intake_report.json", {"pii_suspects": ["patient_name"]}
    )
    text = call("verify_audit_trail", {"project_id": project.id}, error=True)
    assert "沒有放行紀錄" in text


def test_pii_is_not_released_without_a_project(tmp_path, monkeypatch):
    _, _, calls = _pii_project(tmp_path, monkeypatch)
    session = get_session()
    monkeypatch.setattr(session, "_active_project_id", None)
    before = set(session.list_datasets())
    text = call("load_dataset", {**calls["load_dataset"], "pii_release_reason": REASON}, error=True)
    assert "init_project" in text
    assert set(session.list_datasets()) == before


# ── Documentation ────────────────────────────────────────────────────


@pytest.mark.parametrize("guide", AGENT_GUIDES)
def test_agent_guides_describe_every_gate(guide):
    content = (ROOT / guide).read_text(encoding="utf-8")
    for argument in (
        "analysis_engine",
        "engine_deviation_reason",
        "expected_expansion_sha256",
        "pii_release_reason",
    ):
        assert argument in content, f"{guide} does not explain {argument}"
    assert "自動委派" not in content


def test_agents_guide_uses_the_current_phase_numbers():
    content = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    execute, report, audit, improve = (
        str(int(phase.value.split("_")[1]))
        for phase in (
            PipelinePhase.EXECUTE_EXPLORATION,
            PipelinePhase.REPORT_ASSEMBLY,
            PipelinePhase.AUDIT_REVIEW,
            PipelinePhase.AUTO_IMPROVE,
        )
    )
    hooks = dict(re.findall(r"^\| ([HS]-\d{3}) \| [^|]+ \| ([^|]+?) \|", content, flags=re.M))
    assert hooks["H-005"] == hooks["H-006"] == report
    assert hooks["H-009"] == hooks["S-011"] == execute
    assert hooks["H-007"] == f"{execute}+"
    for phase, tool in (
        (report, "assemble_report"),
        (audit, "run_audit"),
        (improve, "export_handoff"),
    ):
        assert f"Phase {phase} {tool}\n" in content


def test_control_manifest_matches_the_gates():
    from rde.infrastructure.adapters.analysis_delegator import ANALYSIS_ENGINES

    manifest = yaml.safe_load((ROOT / ".github/agent-control.yaml").read_text(encoding="utf-8"))
    registration = manifest["phase_controls"]["plan_registration"]
    tools = {tool.name: tool for tool in asyncio.run(create_server().list_tools())}

    def properties(name):
        return tools[name].input_schema["properties"]

    engine = registration["analysis_engine"]
    assert tuple(engine["allowed"]) == ANALYSIS_ENGINES
    assert properties("register_analysis_plan")[engine["argument"]]["default"] == engine["default"]
    assert engine["override_argument"] in properties("run_advanced_analysis")
    expansion = registration["methodology_expansion"]
    assert expansion["confirmation_argument"] in properties("register_analysis_plan")
    pii = manifest["override_controls"]["pii_detection"]
    for tool in pii["tools"]:
        assert "pii_release_reason" in properties(tool)
    assert pii["override_log"].startswith(PipelinePhase.DATA_INTAKE.value + "/")
