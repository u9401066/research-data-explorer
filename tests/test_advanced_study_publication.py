"""Main MCP analyses retain original figures, source closure and no-refit editions."""

import asyncio
import hashlib
import json
import uuid

import httpx
import pytest

from rde.application.pipeline import PipelinePhase
from rde.application.session import DatasetEntry, get_session
from rde.infrastructure.adapters.analysis_delegator import AnalysisDelegator
from rde.infrastructure.adapters.pandas_loader import PandasLoader
from rde.interface.mcp.server import create_server
from rde.interface.mcp.tools._shared.advanced_study import advanced_study_source
from rde.infrastructure.visualization.advanced_publication import PRIMARY_SCOPE, SCOPE
from test_advanced_publication import saved
from test_exploration_branch_loop import _make_phase8_ready_project, _textify_tool_result


def call(name, arguments, *, error=False):
    response = asyncio.run(create_server().call_tool(name, arguments))
    text = _textify_tool_result(response)
    if not error:
        assert not response.is_error and "❌" not in text, text
    return text


def setup(tmp_path, monkeypatch, method):
    import rde.infrastructure.adapters as adapters

    _, initial = saved(tmp_path, method, zero_cell=method == "risk_estimates")
    project, store = _make_phase8_ready_project(tmp_path)
    from rde.domain.models.dataset import Dataset, DatasetMetadata

    path = tmp_path / "original.csv"
    metadata = DatasetMetadata(path, "csv", path.stat().st_size)
    frame, variables, count, _ = PandasLoader().load(metadata)
    dataset = Dataset(id="demo-dataset", metadata=metadata)
    dataset.mark_loaded(variables, count)
    get_session().register_dataset(dataset, frame)
    project.dataset_ids = [dataset.id]
    engine = AnalysisDelegator()
    engine._automl_available = False
    monkeypatch.setattr(adapters, "get_analysis_delegator", lambda: engine)
    args = {k: v for k, v in initial["analysis_contract"].items() if k != "tool"}
    return project, store, DatasetEntry(dataset, frame), {**args, "dataset_id": dataset.id}


@pytest.mark.parametrize(
    "method", ["logistic_regression", "multiple_regression", "risk_estimates", "propensity_score"]
)
def test_main_mcp_figures_history_no_refit_and_retained_evidence(tmp_path, monkeypatch, method):
    project, store, entry, args = setup(tmp_path, monkeypatch, method)
    text = call("run_advanced_analysis", args)
    phase = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
    paths = list(phase.glob("advanced_study_*.json"))
    assert len(paths) == 1
    path = paths[0]
    record = json.loads(path.read_bytes())
    assert record["result"]["spec"]["family"] == "advanced_analysis"
    assert record["publication_scope"] == "main_analysis"
    assert "保存計畫及偏離紀錄" in text and "個案納入與排除" in text
    assert text.count("![advanced_") == len(record["figures"])
    for figure in record["figures"]:
        assert PRIMARY_SCOPE in figure["publication"]["caption_en"]
        assert SCOPE not in figure["publication"]["caption_en"]
        assert figure["publication"]["text_outside_canvas"] == []
    originals = {
        p: p.read_bytes()
        for p in [path, *[project.output_dir / a["path"] for a in record["artifacts"]]]
    }
    if method == "logistic_regression":
        # Identical roles may be rerun: neither old bytes nor old manifest entries disappear.
        call("run_advanced_analysis", args)
        assert len(list(phase.glob("advanced_study_*.json"))) == 2
        manifest = store.load(PipelinePhase.EXECUTE_EXPLORATION, "visualization_manifest.json")
        assert len(manifest) == len(record["figures"]) * 2
        assert all(p.read_bytes() == raw for p, raw in originals.items())
    monkeypatch.setattr(AnalysisDelegator, "run_analysis", lambda *a, **kw: pytest.fail("Refit"))
    monkeypatch.setattr(PandasLoader, "load", lambda *a, **kw: pytest.fail("Reload"))
    # Historical editing must use retained evidence even when the live upload/plan changes.
    entry.dataset.metadata.file_path.unlink()
    plan = project.artifacts_dir / PipelinePhase.PLAN_REGISTRATION.value / "analysis_plan.yaml"
    plan.write_text("later unrelated plan revision")
    edition_args = {
        "project_id": project.id,
        "study_artifact": path.name,
        "expected_record_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "preset_id": "journal-neutral-english-v1",
        "edition_id": str(uuid.uuid4()),
        "start_number": 9,
        "captions": {"1": {"caption_en": "Author-reviewed figure caption."}},
    }
    edition = json.loads(call("render_publication_figures", edition_args))
    assert edition["publication_scope"] == "main_analysis"
    assert edition["source_binding"] == record["input_evidence"]["source_binding"]
    assert edition["figures"][0]["publication"]["figure_number"] == 9
    assert PRIMARY_SCOPE in edition["figures"][0]["publication"]["caption_en"]
    assert json.loads(call("render_publication_figures", edition_args)) == edition
    assert all(p.read_bytes() == raw for p, raw in originals.items())
    source_snapshot = project.output_dir / record["source"]["snapshot"]
    for damaged in [path, source_snapshot, *originals.keys()]:
        original = damaged.read_bytes()
        damaged.write_bytes(b"corrupted saved evidence")
        try:
            with pytest.raises((ValueError, KeyError, TypeError)):
                advanced_study_source(project, path.name, edition_args["expected_record_sha256"])
        finally:
            damaged.write_bytes(original)


def test_render_failure_keeps_complete_numerical_evidence(tmp_path, monkeypatch):
    import rde.interface.mcp.tools._shared.advanced_study as study

    project, _, _, args = setup(tmp_path, monkeypatch, "logistic_regression")

    def fail(*a, **kw):
        raise RuntimeError("Synthetic renderer failure")

    monkeypatch.setattr(study, "figures", fail)
    text = call("run_advanced_analysis", args, error=True)
    assert "Synthetic renderer failure" in text
    phase = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
    assert not list(phase.glob("advanced_study_*.json"))
    numerical = list(phase.glob("advanced_studies/*/numerical-evidence.json"))
    assert len(numerical) == 1
    record = json.loads(numerical[0].read_bytes())
    assert record["analysis_result"]["model_evidence"]["rows"]
    attempt = json.loads(numerical[0].with_name("render-attempt.json").read_bytes())
    assert attempt["status"] == "failed"
    assert "Synthetic renderer failure" in attempt["error"]


def test_failed_delegation_reaches_output_artifacts_and_decision_log(tmp_path, monkeypatch):
    import rde.infrastructure.adapters as adapters

    project, _, _, args = setup(tmp_path, monkeypatch, "logistic_regression")
    engine = adapters.get_analysis_delegator()
    engine._automl_available = True

    def fail(*_args):
        response = httpx.Response(
            500, request=httpx.Request("POST", "http://localhost:8003/analyze")
        )
        response.raise_for_status()

    monkeypatch.setattr(engine, "_run_automl", fail)
    text = call("run_advanced_analysis", args)
    assert "HTTP 500" in text

    phase = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
    (raw,) = phase.glob("advanced_analysis_*.json")
    delegation = json.loads(raw.read_text(encoding="utf-8"))["delegation"]
    assert (delegation["status"], delegation["http_status"]) == ("failed", 500)
    (markdown,) = phase.glob("advanced_analysis_*.md")
    assert "HTTP 500" in markdown.read_text(encoding="utf-8")

    logger = get_session().get_logger(project.id)
    entry = next(
        row for row in logger.read_decisions() if row["tool_used"] == "run_advanced_analysis"
    )
    assert entry["parameters"]["delegation"] == delegation
    assert logger.verify_append_only()[0]


def _fail_with_http_500(*_args):
    request = httpx.Request("POST", "http://localhost:8003/analyze")
    httpx.Response(500, request=request).raise_for_status()


def test_the_reply_names_the_engine_failure_when_both_engines_fail(tmp_path, monkeypatch):
    import rde.infrastructure.adapters as adapters

    _, _, _, args = setup(tmp_path, monkeypatch, "logistic_regression")
    engine = adapters.get_analysis_delegator()
    engine._automl_available = True
    monkeypatch.setattr(engine, "_run_automl", _fail_with_http_500)
    monkeypatch.setattr(
        engine, "_run_local", lambda *_: {"source": "local", "result": {"error": "no local"}}
    )
    text = call("run_advanced_analysis", args, error=True)
    assert "no local" in text and "HTTP 500" in text
    assert "以下結果由本地引擎產生" not in text


@pytest.mark.parametrize("local_fails", [False, True])
def test_branch_engine_failure_reaches_the_ledger_log_and_reply(tmp_path, monkeypatch, local_fails):
    import rde.infrastructure.adapters as adapters

    project, store, entry, args = setup(tmp_path, monkeypatch, "logistic_regression")
    engine = adapters.get_analysis_delegator()
    engine._automl_available = True
    monkeypatch.setattr(engine, "_run_automl", _fail_with_http_500)
    if local_fails:
        monkeypatch.setattr(
            engine, "_run_local", lambda *_: {"source": "local", "result": {"error": "no local"}}
        )
    contract = {k: v for k, v in args.items() if k != "dataset_id"}
    call(
        "start_autoresearch_run",
        {
            "project_id": project.id,
            "max_tasks": 1,
            "max_branches": 1,
            "include_builtin_suggestions": False,
            "agent_proposals": [
                {
                    "hypothesis": "Engineering check",
                    "reason": "Engine failure evidence",
                    "variables": list(entry.dataframe.columns),
                    "analysis_contract": {**contract, "tool": "run_advanced_analysis"},
                }
            ],
        },
    )
    text = call("run_autoresearch_next_task", {"project_id": project.id})
    assert "HTTP 500" in text
    decision = get_session().get_logger(project.id).read_decisions()[-1]
    assert decision["parameters"]["delegation"]["http_status"] == 500
    assert "HTTP 500" in decision["result_summary"]
    ledger = store.load(PipelinePhase.EXECUTE_EXPLORATION, "experiment_ledger.jsonl")[-1]
    assert ledger["parameters"]["delegation"]["http_status"] == 500
    assert ledger["status"] == ("failed" if local_fails else "completed")


def test_audit_traceability_fails_when_the_log_was_changed(tmp_path, monkeypatch):
    project, store, _, args = setup(tmp_path, monkeypatch, "logistic_regression")
    call("run_advanced_analysis", args)
    store.save(PipelinePhase.REPORT_ASSEMBLY, "eda_report.md", "# Report")

    def traceability():
        call("run_audit", {"project_id": project.id}, error=True)
        report = store.load(PipelinePhase.AUDIT_REVIEW, "audit_report.json")
        return next(c for c in report["checks"] if c["category"] == "traceability")

    assert traceability()["passed"]
    log = store.get_path(PipelinePhase.EXECUTE_EXPLORATION, "decision_log.jsonl")
    original = log.read_text(encoding="utf-8")
    changed = original.replace("run_advanced_analysis", "another_tool", 1)
    assert changed != original
    log.write_text(changed, encoding="utf-8")
    result = traceability()
    assert result["score"] == 10
    assert not result["passed"]
