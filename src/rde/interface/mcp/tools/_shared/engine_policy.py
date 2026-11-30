"""Read the analysis engine fixed by the locked plan."""

from __future__ import annotations

from typing import Any

from rde.application.pipeline import PipelinePhase
from rde.infrastructure.persistence.artifact_store import ArtifactStore


def locked_engine(project: Any) -> str | None:
    """Return the planned engine, or None for plans locked before it was recorded."""
    plan = ArtifactStore(project.artifacts_dir).load(
        PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml"
    )
    return plan.get("analysis_engine") if isinstance(plan, dict) else None
