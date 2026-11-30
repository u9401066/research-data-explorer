"""Decision Logger — Append-only audit trail for the EDA pipeline.

Provides three append-only JSONL logs:
  - decision_log.jsonl: Records every analysis decision during Phase 8
  - deviation_log.jsonl: Records deviations from the registered plan
  - pii_release_log.jsonl (Phase 1): Records each release of suspected PII. It
    is separate because a decision entry would count as Phase 8 work.

All logs are append-only (H-010). New entries are hash-chained; see log_chain.
"""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from rde.application import log_chain
from rde.application.pipeline import PipelinePhase

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DecisionEntry:
    """A single analysis decision record."""

    timestamp: str
    phase: str
    action: str
    tool_used: str
    parameters: dict[str, Any]
    rationale: str
    result_summary: str
    artifacts_produced: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DeviationEntry:
    """A record of deviation from the registered analysis plan."""

    timestamp: str
    phase: str
    planned_action: str
    actual_action: str
    reason: str
    impact_assessment: str


class DecisionLogger:
    """Append-only logger for analysis decisions and plan deviations."""

    def __init__(self, artifacts_dir: Path) -> None:
        phase_dir = artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
        self._decision_log = phase_dir / "decision_log.jsonl"
        self._deviation_log = phase_dir / "deviation_log.jsonl"
        self._pii_release_log = (
            artifacts_dir / PipelinePhase.DATA_INTAKE.value / "pii_release_log.jsonl"
        )
        self._decision_line_count: int | None = None
        self._deviation_line_count: int | None = None

    def _append(self, path: Path, data: dict[str, Any]) -> None:
        before = log_chain.append(path, data)
        if before.status == "failed":
            logger.error("[H-010] %s", before.message)

    def _count_lines(self, path: Path) -> int:
        if not path.exists():
            return 0
        with open(path, "r", encoding="utf-8") as f:
            return sum(1 for _ in f)

    def log_decision(
        self,
        phase: str,
        action: str,
        tool_used: str,
        parameters: dict[str, Any],
        rationale: str,
        result_summary: str,
        artifacts: list[str] | None = None,
    ) -> DecisionEntry:
        """Append a decision entry to the decision log."""
        entry = DecisionEntry(
            timestamp=datetime.now().isoformat(),
            phase=phase,
            action=action,
            tool_used=tool_used,
            parameters=parameters,
            rationale=rationale,
            result_summary=result_summary,
            artifacts_produced=artifacts or [],
        )
        self._append(self._decision_log, asdict(entry))
        return entry

    def log_deviation(
        self,
        phase: str,
        planned_action: str,
        actual_action: str,
        reason: str,
        impact_assessment: str,
    ) -> DeviationEntry:
        """Append a deviation entry to the deviation log."""
        entry = DeviationEntry(
            timestamp=datetime.now().isoformat(),
            phase=phase,
            planned_action=planned_action,
            actual_action=actual_action,
            reason=reason,
            impact_assessment=impact_assessment,
        )
        self._append(self._deviation_log, asdict(entry))
        return entry

    def log_pii_release(
        self, *, tool: str, source: dict[str, Any], columns: list[str], reason: str
    ) -> dict[str, Any]:
        """Record a release of suspected PII before the data is made available.

        Raises ValueError if earlier records were damaged, so the caller must
        not release the data. Only column names are stored, never values.
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "tool": tool,
            "source": source,
            "columns": columns,
            "reason": reason,
        }
        before = log_chain.append(self._pii_release_log, entry)
        if before.status == "failed":
            raise ValueError(f"[H-010] {before.message}")
        return entry

    def read_pii_releases(self) -> list[dict[str, Any]]:
        """Read all PII release entries."""
        if not self._pii_release_log.exists():
            return []
        lines = self._pii_release_log.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def snapshot_line_counts(self) -> tuple[int, int]:
        """Snapshot current line counts for H-010 verification."""
        self._decision_line_count = self._count_lines(self._decision_log)
        self._deviation_line_count = self._count_lines(self._deviation_log)
        return self._decision_line_count, self._deviation_line_count

    def verify_append_only(self) -> tuple[bool, str]:
        """Return whether no H-010 violation was found, with details.

        Legacy lines are not a violation, but they are not verified either.
        Use integrity_status() to tell the two apart.
        """
        status, message = self.integrity_status()
        return status != "failed", message

    def integrity_status(self) -> tuple[str, str]:
        """Return verified, legacy_unverified or failed, with details (H-010)."""
        states = [
            log_chain.inspect(log)
            for log in (self._decision_log, self._deviation_log, self._pii_release_log)
        ]
        failures = [state.message for state in states if state.status == "failed"]
        shrunk = self._shrunk_since_snapshot()
        if shrunk and not failures:
            failures = [shrunk]
        if failures:
            return "failed", "; ".join(failures)
        legacy = [state.message for state in states if state.status == "legacy_unverified"]
        if legacy:
            return "legacy_unverified", "; ".join(legacy)
        return "verified", "Append-only integrity verified."

    def _shrunk_since_snapshot(self) -> str | None:
        """Catch lines lost this session, including unchained legacy lines."""
        if self._decision_line_count is None or self._deviation_line_count is None:
            return None

        current_decision = self._count_lines(self._decision_log)
        current_deviation = self._count_lines(self._deviation_log)

        baseline_decision = self._decision_line_count
        baseline_deviation = self._deviation_line_count

        if current_decision < baseline_decision:
            return f"decision_log.jsonl shrank: {baseline_decision} → {current_decision}"
        if current_deviation < baseline_deviation:
            return f"deviation_log.jsonl shrank: {baseline_deviation} → {current_deviation}"
        return None

    def read_decisions(self) -> list[dict[str, Any]]:
        """Read all decision log entries."""
        if not self._decision_log.exists():
            return []
        entries = []
        with open(self._decision_log, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
        return entries

    def read_deviations(self) -> list[dict[str, Any]]:
        """Read all deviation log entries."""
        if not self._deviation_log.exists():
            return []
        entries = []
        with open(self._deviation_log, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
        return entries

    @property
    def decision_count(self) -> int:
        return self._count_lines(self._decision_log)

    @property
    def deviation_count(self) -> int:
        return self._count_lines(self._deviation_log)
