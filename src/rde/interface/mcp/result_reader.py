"""Validate local MCP responses against the producer's existing wire model."""

import hashlib
from pathlib import Path
from typing import Any

from rde.interface.mcp.results import RdeResult


def read_tool_result(name: str, result: Any) -> RdeResult:
    payload = result.structured_content
    if result.is_error and not payload:
        raise RuntimeError(f"{name}: MCP rejected the call before returning an RDE result")
    if not isinstance(payload, dict) or not RdeResult.model_fields.keys() <= payload.keys():
        raise RuntimeError(f"{name}: missing RDE result contract")
    envelope = RdeResult.model_validate(payload, strict=True)
    if envelope.tool != name:
        raise RuntimeError(f"{name}: mismatched RDE tool")
    if result.is_error or envelope.status != "ok" or envelope.error:
        code = envelope.error.code if envelope.error else "MCP_ERROR"
        raise RuntimeError(f"{name}: {code}")
    return envelope


def intake_dataset_id(intake: RdeResult, project_id: str | None) -> str:
    dataset_id = intake.data.get("dataset_id")
    if not project_id or intake.context.project_id != project_id:
        raise RuntimeError("run_intake: wrong project")
    if (
        not isinstance(dataset_id, str)
        or not dataset_id
        or dataset_id not in intake.context.dataset_ids
    ):
        raise RuntimeError("run_intake: missing or mismatched dataset")
    return dataset_id


def verified_report_path(workspace: Path, project_id: str, result: RdeResult) -> Path:
    relative = "artifacts/phase_10_report_assembly/eda_report.md"
    refs = [ref for ref in result.artifacts if ref.relative_path == relative]
    root = result.context.project_root
    if not root or result.context.project_id != project_id or len(refs) != 1:
        raise RuntimeError("assemble_report: missing or ambiguous project report")
    project = Path(root).resolve()
    report = (project / relative).resolve()
    if (
        refs[0].project_id != project_id
        or project.parent != (workspace / "data" / "projects").resolve()
        or not project.is_relative_to(workspace.resolve())
        or not report.is_relative_to(project)
    ):
        raise RuntimeError("assemble_report: report outside the current project")
    content = report.read_bytes()
    if len(content) != refs[0].bytes or hashlib.sha256(content).hexdigest() != refs[0].sha256:
        raise RuntimeError("assemble_report: report changed after assembly")
    return report
