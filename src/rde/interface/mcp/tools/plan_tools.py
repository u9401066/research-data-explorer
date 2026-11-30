"""Plan Tools — Phase 3-7 concept alignment, planning, registration, and readiness.

All tools return markdown strings.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

from rde.domain.models.variable import VariableRole


_ROLE_ALIASES = {
    "outcome": VariableRole.OUTCOME,
    "outcomes": VariableRole.OUTCOME,
    "target": VariableRole.OUTCOME,
    "targets": VariableRole.OUTCOME,
    "endpoint": VariableRole.OUTCOME,
    "endpoints": VariableRole.OUTCOME,
    "dependent": VariableRole.OUTCOME,
    "dependent_variable": VariableRole.OUTCOME,
    "group": VariableRole.GROUP,
    "groups": VariableRole.GROUP,
    "arm": VariableRole.GROUP,
    "arms": VariableRole.GROUP,
    "treatment": VariableRole.GROUP,
    "exposure": VariableRole.GROUP,
    "predictor": VariableRole.PREDICTOR,
    "predictors": VariableRole.PREDICTOR,
    "independent": VariableRole.PREDICTOR,
    "independent_variable": VariableRole.PREDICTOR,
    "covariate": VariableRole.COVARIATE,
    "covariates": VariableRole.COVARIATE,
    "confounder": VariableRole.COVARIATE,
    "confounders": VariableRole.COVARIATE,
    "adjustment": VariableRole.COVARIATE,
    "id": VariableRole.ID,
    "identifier": VariableRole.ID,
    "unassigned": VariableRole.UNASSIGNED,
}


_COMMON_COVARIATE_KEYWORDS = (
    "age",
    "sex",
    "gender",
    "bmi",
    "weight",
    "height",
    "baseline",
    "comorbidity",
    "severity",
    "apache",
    "sofa",
)


def _normalize_role_key(value: object) -> VariableRole | None:
    normalized = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    if not normalized:
        return None
    if normalized in _ROLE_ALIASES:
        return _ROLE_ALIASES[normalized]
    try:
        return VariableRole(normalized)
    except ValueError:
        return None


def _as_role_name_list(value: str | list[str]) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value]


def _roles_by_role(assignments: dict[str, str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {
        role.value: [] for role in VariableRole if role != VariableRole.UNASSIGNED
    }
    for variable, role in assignments.items():
        if role in grouped:
            grouped[role].append(variable)
    return {role: values for role, values in grouped.items() if values}


def _assign_explicit_variable_roles(
    *,
    variable_roles: dict[str, str | list[str]],
    available_vars: dict[str, Any],
) -> tuple[dict[str, str], list[str]]:
    assignments: dict[str, str] = {}
    errors: list[str] = []

    for raw_key, raw_value in variable_roles.items():
        # Accept both role -> variables and variable -> role mappings to reduce no-code friction.
        if raw_key in available_vars and isinstance(raw_value, str):
            role_enum = _normalize_role_key(raw_value)
            if role_enum is None:
                errors.append(f"Invalid role '{raw_value}' for variable '{raw_key}'.")
                continue
            available_vars[raw_key].role = role_enum
            assignments[raw_key] = role_enum.value
            continue

        role_enum = _normalize_role_key(raw_key)
        if role_enum is None:
            errors.append(f"Invalid role key '{raw_key}'.")
            continue

        for variable_name in _as_role_name_list(raw_value):
            if variable_name not in available_vars:
                errors.append(f"Unknown variable '{variable_name}' for role '{raw_key}'.")
                continue
            available_vars[variable_name].role = role_enum
            assignments[variable_name] = role_enum.value

    return assignments, errors


def _infer_variable_roles_from_question(
    *,
    variables: list[Any],
    research_question: str,
) -> tuple[dict[str, str], list[str]]:
    from rde.domain.services.autonomous_eda_planner import AutonomousEDAPlanner

    planner = AutonomousEDAPlanner()
    analyzable = [
        variable
        for variable in variables
        if variable.is_analyzable() and not variable.is_pii_suspect
    ]
    question_terms = planner._question_terms(research_question)
    outcomes = planner._pick_outcomes(analyzable, question_terms=question_terms)
    groups = planner._pick_groups(analyzable, outcomes=outcomes, question_terms=question_terms)
    predictors = planner._pick_predictors(
        analyzable,
        outcomes,
        groups,
        question_terms=question_terms,
    )

    assignments: dict[str, str] = {}
    for variable in groups[:2]:
        assignments[variable.name] = VariableRole.GROUP.value
    for variable in outcomes[:4]:
        assignments[variable.name] = VariableRole.OUTCOME.value
    for variable in predictors[:10]:
        if variable.name in assignments:
            continue
        lowered = variable.name.lower()
        role = (
            VariableRole.COVARIATE
            if any(keyword in lowered for keyword in _COMMON_COVARIATE_KEYWORDS)
            else VariableRole.PREDICTOR
        )
        assignments[variable.name] = role.value

    warnings: list[str] = []
    if assignments:
        warnings.append(
            "Heuristic role mapping was inferred from the research question and schema; review before confirm=true."
        )
    return assignments, warnings


def _normalized_plan_family(entry: dict[str, Any]) -> str | None:
    entry_type = str(entry.get("type", "")).strip()
    if not entry_type:
        return None
    normalized = entry_type.lower().replace("-", "_").replace(" ", "_")
    if normalized == "run_advanced_analysis":
        analysis_type = str(entry.get("analysis_type", "")).strip()
        if analysis_type:
            normalized = analysis_type.lower().replace("-", "_").replace(" ", "_")
    alias_map = {
        "descriptive": "analyze_variable",
        "univariate": "analyze_variable",
        "table_one": "generate_table_one",
    }
    return alias_map.get(normalized, normalized)


_READINESS_VARIABLE_KEYS = {
    "variables",
    "outcome_variables",
    "outcomes",
    "covariates",
    "predictors",
    "target_variable",
    "dependent_variable",
    "group_variable",
    "time_variable",
    "subject_variable",
    "id_variable",
}


def _append_unique(values: list[str], value: object) -> None:
    text = str(value).strip()
    if text and text not in values:
        values.append(text)


def _collect_plan_variable_names(
    value: Any, names: list[str], *, variable_values: bool = False
) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in _READINESS_VARIABLE_KEYS:
                _collect_plan_variable_names(item, names, variable_values=True)
            elif isinstance(item, (dict, list, tuple)):
                _collect_plan_variable_names(item, names)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _collect_plan_variable_names(item, names, variable_values=variable_values)
        return
    if isinstance(value, str) and variable_values:
        _append_unique(names, value)


def _collect_role_variable_names(roles: dict[str, Any] | None, names: list[str]) -> None:
    if not isinstance(roles, dict):
        return

    role_map = roles.get("variable_roles")
    if isinstance(role_map, dict):
        for variable in role_map:
            _append_unique(names, variable)

    for key, value in roles.items():
        if key == "variable_roles":
            continue
        role = _normalize_role_key(key)
        if role is None or role == VariableRole.UNASSIGNED:
            continue
        _collect_plan_variable_names(value, names, variable_values=True)


def _build_readiness_variable_scope(
    *,
    variables: list[Any],
    plan: dict[str, Any] | None,
    roles: dict[str, Any] | None,
) -> dict[str, Any]:
    """Return the Phase 7 variable scope implied by the locked plan.

    Phase 7 is a gate for the registered analysis, not a brute-force scan of
    every raw or derived worksheet column. Keeping the scope explicit prevents
    wide multi-sheet workbooks from timing out and makes the readiness artifact
    auditable.
    """

    variable_index = {variable.name: variable for variable in variables}
    planned_names: list[str] = []
    _collect_role_variable_names(roles, planned_names)

    if isinstance(plan, dict):
        for analysis in plan.get("analyses", []) or []:
            _collect_plan_variable_names(analysis, planned_names)

    present = [name for name in planned_names if name in variable_index]
    missing = [name for name in planned_names if name not in variable_index]
    if present:
        scoped = present
        source = "locked_plan_and_concept_roles"
    else:
        scoped = [variable.name for variable in variables]
        source = "full_dataset_fallback"

    continuous: list[str] = []
    collinearity: list[str] = []
    missing_pattern: list[str] = []
    groups: list[str] = []

    for name in scoped:
        variable = variable_index.get(name)
        if variable is None:
            continue
        role = getattr(variable.role, "value", str(variable.role))
        variable_type = getattr(variable.variable_type, "value", str(variable.variable_type))
        if role == VariableRole.GROUP.value:
            groups.append(name)
        if role == VariableRole.ID.value or variable_type == "id":
            continue
        missing_pattern.append(name)
        if variable_type in {"continuous", "biomarker"} and role != VariableRole.GROUP.value:
            continuous.append(name)
            # Outcome-predictor association is not predictor collinearity.
            if role != VariableRole.OUTCOME.value:
                collinearity.append(name)

    return {
        "source": source,
        "variables": scoped,
        "continuous_variables": continuous,
        "collinearity_variables": collinearity,
        "missing_pattern_variables": missing_pattern,
        "group_variables": groups,
        "missing_from_dataset": missing,
        "counts": {
            "planned_or_role_variables": len(planned_names),
            "scoped_variables": len(scoped),
            "continuous_variables": len(continuous),
            "collinearity_variables": len(collinearity),
            "missing_pattern_variables": len(missing_pattern),
            "missing_from_dataset": len(missing),
        },
    }


def _merge_methodology_expansion(
    analyses: list[dict[str, Any]],
    proposal_blueprint: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    merged = [dict(entry) for entry in analyses if isinstance(entry, dict)]
    existing_families = {
        family
        for entry in merged
        for family in [_normalized_plan_family(entry)]
        if family is not None
    }
    existing_visualizations = {
        (
            str(entry.get("plot_type", "")).lower(),
            tuple(str(value) for value in entry.get("variables", [])),
            str(entry.get("group_variable")) if entry.get("group_variable") is not None else None,
        )
        for entry in merged
        if str(entry.get("type", "")).lower() == "visualization"
    }
    added_labels: list[str] = []

    for entry in proposal_blueprint:
        if not isinstance(entry, dict):
            continue
        if str(entry.get("type", "")).lower() == "visualization":
            viz_key = (
                str(entry.get("plot_type", "")).lower(),
                tuple(str(value) for value in entry.get("variables", [])),
                str(entry.get("group_variable"))
                if entry.get("group_variable") is not None
                else None,
            )
            if viz_key in existing_visualizations:
                continue
            new_entry = dict(entry)
            new_entry.setdefault("required", False)
            new_entry.setdefault("origin", "methodology_expansion")
            merged.append(new_entry)
            existing_visualizations.add(viz_key)
            added_labels.append(f"visualization:{new_entry.get('plot_type', 'plot')}")
            continue
        family = _normalized_plan_family(entry)
        if family is None or family in existing_families:
            continue
        new_entry = dict(entry)
        new_entry.setdefault("required", False)
        new_entry.setdefault("origin", "methodology_expansion")
        merged.append(new_entry)
        existing_families.add(family)
        added_labels.append(family)

    return merged, added_labels


def _expansion_sha256(payload: dict[str, Any]) -> str:
    """Identify the exact expanded plan a user is asked to confirm."""
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _render_greedy_plan_markdown(
    proposal: dict[str, Any],
    *,
    artifact_json: str,
    artifact_md: str,
    plan_locked: bool,
    review_json: str | None = None,
    review_md: str | None = None,
    schedule_json: str | None = None,
    schedule_md: str | None = None,
    enrich_json: str | None = None,
    enrich_md: str | None = None,
    script_path: str | None = None,
) -> str:
    draft_selected = proposal.get("draft_selected", [])
    selected = proposal.get("selected", [])
    schedule = proposal.get("execution_schedule", [])
    enrichment_rounds = proposal.get("enrichment_rounds", [])
    review = proposal.get("review") or {}
    warnings = proposal.get("warnings", [])
    coverage = proposal.get("coverage_tags", [])
    lines = ["# 🧭 Greedy Autonomous EDA Proposal (Phase 4)\n"]
    lines.append(f"- **策略:** {proposal.get('strategy', 'greedy_coverage_under_budget')}")
    lines.append(f"- **資料集:** `{proposal.get('dataset_id', '')}`")
    lines.append(f"- **研究問題:** {proposal.get('research_question') or '(未指定)'}")
    lines.append(f"- **候選池大小:** {proposal.get('candidate_pool_size', 0)}")
    lines.append(f"- **draft 分析數:** {len(draft_selected)}")
    lines.append(f"- **選入分析數:** {len(selected)}")
    lines.append(f"- **涵蓋面向:** {', '.join(coverage) if coverage else '(無)'}")
    if review:
        lines.append(f"- **內部 review 狀態:** {review.get('status', 'unknown')}")
        lines.append(
            f"- **方法學最低建議分析數:** {review.get('recommended_analysis_floor', len(selected))}"
        )
        lines.append(
            f"- **學術級目標分析數:** {review.get('academic_analysis_target', review.get('recommended_analysis_floor', len(selected)))}"
        )
        lines.append(
            f"- **production 級目標分析數:** {review.get('production_analysis_target', review.get('academic_analysis_target', review.get('recommended_analysis_floor', len(selected))))}"
        )
        lines.append(f"- **目前完整度 tier:** {review.get('completeness_tier', 'unknown')}")
        lines.append(
            f"- **初始 budget / soft budget:** {review.get('requested_analysis_budget', len(draft_selected))} / {review.get('soft_analysis_budget', len(selected))}"
        )

    if plan_locked:
        lines.append(
            "\n⚠️ **目前計畫已鎖定。以下內容僅能作為偏離評估或下一輪分析草案，不能直接覆蓋既有 plan。**"
        )

    if warnings:
        lines.append("\n## 注意事項")
        for warning in warnings:
            lines.append(f"- {warning}")

    if review:
        lines.append("\n## 內部 Review / Repair")
        signals = review.get("complexity_signals", {})
        if signals:
            lines.append(f"- **complexity signals:** {signals}")
        checks = review.get("checks", [])
        if checks:
            lines.append("- **方法學檢查:**")
            for check in checks:
                lines.append(
                    f"  - [{check.get('status', 'unknown')}] {check.get('name')}: {check.get('detail')}"
                )
        repair_actions = review.get("repair_actions", [])
        if repair_actions:
            lines.append("- **修正動作:**")
            for action in repair_actions:
                replacement = (
                    f" (replaced {action.get('replaced_label')})"
                    if action.get("replaced_label")
                    else ""
                )
                lines.append(
                    f"  - {action.get('action')}: {action.get('candidate_label')} — {action.get('reason')}{replacement}"
                )
        review_warnings = review.get("warnings", [])
        if review_warnings:
            lines.append("- **review warnings:**")
            for warning in review_warnings:
                lines.append(f"  - {warning}")

    if enrichment_rounds:
        lines.append("\n## Plan Enrich Rounds")
        for round_info in enrichment_rounds:
            lines.append(
                f"- **round {round_info.get('round_index', '?')}:** added {round_info.get('added_candidate_labels', [])}"
            )
            lines.append(
                f"  - coverage: {round_info.get('coverage_before', [])} → {round_info.get('coverage_after', [])}"
            )
            lines.append(f"  - rationale: {round_info.get('rationale', '')}")

    if schedule:
        lines.append("\n## Phase 8 Execution Schedule")
        for step in schedule:
            depends_on = ", ".join(step.get("depends_on", [])) or "(none)"
            lines.append(
                f"{step.get('order', 0)}. **{step.get('analysis_label', '')}** via `{step.get('tool_name', '')}`"
                f" [{step.get('stage', '')}]"
            )
            lines.append(f"   - depends_on: {depends_on}")
            lines.append(f"   - variables: {step.get('variables', [])}")
            lines.append(f"   - rationale: {step.get('rationale', '')}")

    if selected:
        lines.append("\n## 建議優先順序（review 後）")
        for index, entry in enumerate(selected, 1):
            label = entry.get("analysis_type") or entry.get("type")
            lines.append(
                f"{index}. **{label}** (score={entry.get('score', 0)})"
                f"\n   - variables: {entry.get('variables', [])}"
                f"\n   - rationale: {entry.get('rationale', '')}"
                f"\n   - coverage: {entry.get('coverage_tags', [])}"
            )
            visualizations = entry.get("visualizations", [])
            if visualizations:
                lines.append("   - visualizations:")
                for viz in visualizations:
                    lines.append(
                        f"     - {viz.get('plot_type')} {viz.get('variables')}"
                        + (
                            f" grouped by {viz.get('group_variable')}"
                            if viz.get("group_variable")
                            else ""
                        )
                    )

    blueprint = proposal.get("plan_blueprint", [])
    lines.append("\n## Phase 4 可直接鎖定的 blueprint")
    lines.append("```json")
    lines.append(json.dumps(blueprint, indent=2, ensure_ascii=False))
    lines.append("```")
    lines.append(
        "\n**下一步:** 檢查這份 greedy blueprint，必要時刪減或補充後，用 "
        "`register_analysis_plan(confirm=true)` 鎖定真正要執行的分析。"
    )
    artifact_paths = [artifact_json, artifact_md]
    if review_json:
        artifact_paths.append(review_json)
    if review_md:
        artifact_paths.append(review_md)
    if schedule_json:
        artifact_paths.append(schedule_json)
    if schedule_md:
        artifact_paths.append(schedule_md)
    if enrich_json:
        artifact_paths.append(enrich_json)
    if enrich_md:
        artifact_paths.append(enrich_md)
    if script_path:
        artifact_paths.append(script_path)
    lines.append(f"\n**Artifacts:** {', '.join(f'`{path}`' for path in artifact_paths)}")
    return "\n".join(lines)


def _render_methodology_review_markdown(review: dict[str, Any]) -> str:
    lines = ["# 📏 Plan Methodology Review\n"]
    lines.append(f"- **status:** {review.get('status', 'unknown')}")
    lines.append(f"- **recommended analysis floor:** {review.get('recommended_analysis_floor', 0)}")
    lines.append(
        f"- **academic analysis target:** {review.get('academic_analysis_target', review.get('recommended_analysis_floor', 0))}"
    )
    lines.append(
        f"- **production analysis target:** {review.get('production_analysis_target', review.get('academic_analysis_target', review.get('recommended_analysis_floor', 0)))}"
    )
    lines.append(f"- **completeness tier:** {review.get('completeness_tier', 'unknown')}")
    lines.append(f"- **candidate pool size:** {review.get('candidate_pool_size', 0)}")
    lines.append(f"- **requested analysis budget:** {review.get('requested_analysis_budget', 0)}")
    lines.append(f"- **soft analysis budget:** {review.get('soft_analysis_budget', 0)}")
    lines.append(f"- **draft analysis count:** {review.get('draft_analysis_count', 0)}")
    lines.append(f"- **final analysis count:** {review.get('final_analysis_count', 0)}")
    if review.get("complexity_signals"):
        lines.append(f"- **complexity signals:** {review.get('complexity_signals')}")

    checks = review.get("checks", [])
    if checks:
        lines.append("\n## Checks")
        for check in checks:
            lines.append(
                f"- [{check.get('status', 'unknown')}] **{check.get('name')}**: {check.get('detail')}"
            )

    repair_actions = review.get("repair_actions", [])
    if repair_actions:
        lines.append("\n## Repairs")
        for action in repair_actions:
            replacement = (
                f" (replaced {action.get('replaced_label')})"
                if action.get("replaced_label")
                else ""
            )
            lines.append(
                f"- {action.get('action')}: {action.get('candidate_label')} — {action.get('reason')}{replacement}"
            )

    warnings = review.get("warnings", [])
    if warnings:
        lines.append("\n## Warnings")
        for warning in warnings:
            lines.append(f"- {warning}")

    return "\n".join(lines)


def _render_execution_schedule_markdown(schedule: list[dict[str, Any]]) -> str:
    lines = ["# ▶️ Phase 8 Execution Schedule\n"]
    lines.append(f"- **steps:** {len(schedule)}")

    if not schedule:
        lines.append("\nNo executable schedule was generated.")
        return "\n".join(lines)

    lines.append("\n## Ordered Steps")
    for step in schedule:
        depends_on = ", ".join(step.get("depends_on", [])) or "(none)"
        lines.append(
            f"{step.get('order', 0)}. **{step.get('analysis_label', '')}** via `{step.get('tool_name', '')}`"
            f" [{step.get('stage', '')}]"
        )
        lines.append(f"   - step_id: {step.get('step_id', '')}")
        lines.append(f"   - depends_on: {depends_on}")
        lines.append(f"   - variables: {step.get('variables', [])}")
        lines.append(f"   - rationale: {step.get('rationale', '')}")

    return "\n".join(lines)


def _render_plan_enrichment_markdown(rounds: list[dict[str, Any]]) -> str:
    lines = ["# 🔁 Plan Enrich Rounds\n"]
    lines.append(f"- **rounds:** {len(rounds)}")

    if not rounds:
        lines.append(
            "\nNo additional enrich rounds were applied beyond the initial review/repair pass."
        )
        return "\n".join(lines)

    for round_info in rounds:
        lines.append(f"\n## Round {round_info.get('round_index', '?')}")
        lines.append(f"- **added branches:** {round_info.get('added_candidate_labels', [])}")
        lines.append(
            f"- **coverage:** {round_info.get('coverage_before', [])} → {round_info.get('coverage_after', [])}"
        )
        lines.append(f"- **rationale:** {round_info.get('rationale', '')}")

    return "\n".join(lines)


def register_plan_tools(server: Any) -> None:
    """Register planning and pre-registration MCP tools."""

    @server.tool()
    def align_concept(
        project_id: str | None = None,
        dataset_id: str | None = None,
        research_question: str = "",
        variable_roles: dict[str, str | list[str]] | None = None,
        analysis_scope: str = "inferential",
        confirm: bool = False,
    ) -> str:
        """對齊研究概念與資料 schema（Phase 3）。

        將研究問題對應到實際變數，確認 outcome/predictor/confounder 角色。
        ⚠️ 需要用戶確認 (confirm=true) 後才能解鎖 Phase 4。

        Args:
            project_id: 專案 ID（可選，預設使用當前專案）
            research_question: 研究問題，如 "ICU sepsis 患者 28 天死亡率的影響因素"
            analysis_scope: inferential 須結果角色；descriptive 僅描述已指定欄位，不推定主終點，後續只能鎖定描述性計畫。
            variable_roles: 變數角色指定，格式: {"outcome": "mortality", "group": "treatment", "covariates": ["age", "sex"]}
            confirm: 是否確認概念對齊，必須設為 true 才能解鎖 Phase 4（預設 false）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            fmt_table,
            ensure_phase_ready,
        )
        from rde.interface.mcp.tools._shared.project_context import persist_project
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "align_concept",
            {
                "research_question": research_question,
                "dataset_id": dataset_id,
                "variable_roles": variable_roles,
            },
        )

        recovery_note = ""
        if project_id is None:
            from rde.interface.mcp.tools._shared.project_context import (
                recover_project_context_from_session,
            )

            recovered_project, recovery_note = recover_project_context_from_session(
                research_question=research_question,
                dataset_id=dataset_id,
            )
            if recovered_project is not None:
                project_id = recovered_project.id
            elif recovery_note:
                return fmt_error(recovery_note)

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.CONCEPT_ALIGNMENT,
            project_id=project_id,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None

        try:
            from datetime import datetime
            from rde.application.session import get_session
            from rde.application.pipeline import PipelinePhase, PhaseResult
            from rde.domain.models.project import ProjectStatus
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            session = get_session()

            if research_question:
                project.research_question = research_question

            ds = entry.dataset
            available_vars = {v.name: v for v in ds.variables}

            role_assignments: dict[str, str] = {}
            role_assignment_source = "user"
            role_warnings: list[str] = []
            if analysis_scope not in {"inferential", "descriptive"}:
                return fmt_error("analysis_scope must be inferential or descriptive")
            if variable_roles:
                role_assignments, role_errors = _assign_explicit_variable_roles(
                    variable_roles=variable_roles,
                    available_vars=available_vars,
                )
                if role_errors:
                    return fmt_error(
                        "Concept alignment role mapping is invalid.",
                        "\n".join(f"- {error}" for error in role_errors),
                        suggestion=(
                            "Use schema variable names exactly, e.g. "
                            "{'group': 'treatment', 'outcome': ['success', 'time_sec'], "
                            "'covariates': ['age']}."
                        ),
                    )
            else:
                role_assignment_source = "heuristic"
                role_assignments, role_warnings = _infer_variable_roles_from_question(
                    variables=ds.variables,
                    research_question=project.research_question or research_question,
                )
                for variable_name, role_value in role_assignments.items():
                    available_vars[variable_name].role = VariableRole(role_value)

            if not role_assignments:
                return fmt_error(
                    "Concept alignment could not infer an analyzable variable mapping.",
                    "No outcome/group/predictor roles were assigned from the schema and research question.",
                    suggestion=(
                        "Pass variable_roles explicitly or clarify the research question before "
                        "Phase 4 planning."
                    ),
                )

            if (
                confirm
                and analysis_scope != "descriptive"
                and VariableRole.OUTCOME.value not in set(role_assignments.values())
            ):
                return fmt_error(
                    "Concept alignment requires at least one outcome before confirm=true.",
                    f"Assigned roles: {role_assignments}",
                    suggestion=(
                        "Add an outcome/endpoint/success/time variable to variable_roles or rerun "
                        "align_concept(confirm=false) after clarifying the research question."
                    ),
                )

            analyzable = sum(1 for v in ds.variables if v.is_analyzable())
            unassigned = [
                v.name
                for v in ds.variables
                if v.role == VariableRole.UNASSIGNED and v.is_analyzable()
            ]
            pii_suspects = [v.name for v in ds.variables if v.is_pii_suspect]

            # Save artifacts
            alignment = {
                "research_question": project.research_question,
                "dataset": ds.id,
                "total_variables": len(ds.variables),
                "analyzable_variables": analyzable,
                "analysis_scope": analysis_scope,
                "variable_roles": role_assignments,
                **_roles_by_role(role_assignments),
                "role_assignment_source": role_assignment_source,
                "warnings": role_warnings,
                "unassigned": unassigned,
                "pii_suspects": pii_suspects,
                "confirmed": confirm,
            }

            store = ArtifactStore(project.artifacts_dir)
            store.save(
                PipelinePhase.CONCEPT_ALIGNMENT,
                "concept_alignment.md",
                f"# Concept Alignment\n\n"
                f"## Research Question\n{project.research_question}\n\n"
                f"## Role Assignment Source\n{role_assignment_source}\n\n"
                f"## Variable Roles\n{role_assignments}\n",
            )
            store.save(PipelinePhase.CONCEPT_ALIGNMENT, "variable_roles.json", alignment)

            pipeline = session.get_pipeline(project.id)
            pipeline.mark_started(PipelinePhase.CONCEPT_ALIGNMENT)
            pipeline.mark_completed(
                PhaseResult(
                    phase=PipelinePhase.CONCEPT_ALIGNMENT,
                    completed_at=datetime.now(),
                    success=True,
                    artifacts={"concept_alignment.md": "", "variable_roles.json": ""},
                    user_confirmed=confirm,
                )
            )
            project.advance_to(ProjectStatus.CONCEPT_ALIGNMENT)
            persist_project(project)

            # Build variable table
            headers = ["變數", "類型", "角色", "可分析"]
            rows = [
                [v.name, v.variable_type.value, v.role.value, "✅" if v.is_analyzable() else "❌"]
                for v in ds.variables
            ]
            table = fmt_table(headers, rows)

            assigned_text = ""
            if role_assignments:
                assigned_text = "\n**已指定角色:**\n" + "\n".join(
                    f"- {var} → {role}" for var, role in role_assignments.items()
                )

            if role_assignments:
                assigned_text = (
                    f"\n**Role assignment source:** {role_assignment_source}\n" + assigned_text
                )
            if role_warnings:
                assigned_text += "\n\n**Role mapping warnings:**\n" + "\n".join(
                    f"- {warning}" for warning in role_warnings
                )

            unassigned_text = ""
            if unassigned:
                unassigned_text = f"\n**未指定角色:** {', '.join(unassigned)}\n"

            if recovery_note:
                assigned_text = (
                    f"\n**Project context auto-recovered:** {recovery_note}\n" + assigned_text
                )

            log_tool_result(
                "align_concept", f"{analyzable} analyzable, {len(role_assignments)} assigned"
            )

            return (
                f"# 🔬 概念對齊 (Phase 3)\n\n"
                f"- **研究問題:** {project.research_question or '(未指定)'}\n"
                f"- **資料集:** `{ds.id}`\n"
                f"- **可分析變數:** {analyzable} / {len(ds.variables)}\n"
                f"{assigned_text}{unassigned_text}\n"
                f"{table}\n\n"
                + (
                    "✅ **已確認概念對齊，可進入 Phase 4。**"
                    if confirm
                    else "⚠️ **尚未確認概念對齊。請用 `confirm=true` 重新呼叫後再進入 Phase 4。**"
                )
            )

        except Exception as e:
            log_tool_error("align_concept", e)
            return fmt_error(f"概念對齊失敗: {e}")

    @server.tool()
    def propose_analysis_plan(
        project_id: str | None = None,
        dataset_id: str | None = None,
        max_analyses: int = 8,
        enrich_rounds: int = 1,
        include_advanced: bool = True,
        include_visualizations: bool = True,
        confirm: bool = False,
        clinical_options: dict[str, Any] | None = None,
    ) -> str:
        """產生 greedy autonomous EDA 候選計畫（Phase 4 — Creative Ideation）。

        在 Phase 3 已確認後，根據 schema、variable roles 與研究問題，
        用 deterministic greedy heuristic 產生一份「可直接送入 Phase 5」的
        blueprint，協助 agent 更自主地驅動 EDA。

        提供 clinical_options 時，使用既有臨床契約解析器保留一個完整指定研究，
        不擴增探索方法；confirm=true 必須重送同一份完整設定並核對既存 draft。
        未提供 clinical_options 時包含內部 methodology review + repair，再補足缺失的分析家族。
        `max_analyses` 是初始 greedy budget，不是硬性上限；若 review 認為應保留延伸 EDA 路線，
        planner 會產生 soft-budget expansion 與 Phase 8 execution schedule。
        另外可用 `enrich_rounds` 讓 planner 在 reviewed blueprint 後再多跑幾輪 enrich，
        每輪都只補少量新 branch，避免一次暴衝失控。
        這個工具不會鎖定計畫；真正鎖定仍需 `register_analysis_plan(confirm=true)`。

        Args:
            project_id: 專案 ID（可選，預設使用當前專案）
            dataset_id: 資料集 ID（可選，預設使用當前資料集）
            max_analyses: greedy 初始預算，review 可視需要擴張以保留更多分析路線（預設 8）
            enrich_rounds: reviewed blueprint 後的 enrich 輪數，1 表示只做單輪 review/repair（預設 1）
            include_advanced: 是否納入 regression / ROC / learning-curve 等進階候選（預設 true）
            include_visualizations: 是否同時產生可納入 plan 的 visualization bundle（預設 true）
            clinical_options: 可選完整 inspect_clinical_study/run_clinical_study 契約；指定時 greedy 參數不擴增範圍
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_phase_ready,
        )
        from rde.interface.mcp.tools._shared.project_context import persist_project
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "propose_analysis_plan",
            {
                "dataset_id": dataset_id,
                "max_analyses": max_analyses,
                "enrich_rounds": enrich_rounds,
                "include_advanced": include_advanced,
                "include_visualizations": include_visualizations,
                "confirm": confirm,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.CREATIVE_IDEATION,
            project_id=project_id,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)

        assert project is not None
        assert entry is not None

        try:
            from datetime import datetime
            from rde.application.session import get_session
            from rde.application.pipeline import PhaseResult
            from rde.application.use_cases.propose_analysis_plan import (
                ProposeAnalysisPlanUseCase,
            )
            from rde.domain.models.project import ProjectStatus
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            session = get_session()
            pipeline = session.get_pipeline(project.id)
            store = ArtifactStore(project.artifacts_dir)

            from rde.interface.mcp.tools.clinical_proposal import STRATEGY, propose_clinical_plan

            saved_proposal = store.load(
                PipelinePhase.CREATIVE_IDEATION, "greedy_analysis_candidates.json"
            )
            if clinical_options is not None or (
                confirm
                and isinstance(saved_proposal, dict)
                and saved_proposal.get("strategy") == STRATEGY
            ):
                scope = store.load(PipelinePhase.CONCEPT_ALIGNMENT, "variable_roles.json") or {}
                if scope.get("analysis_scope") == "descriptive":
                    return fmt_error("Descriptive concept scope cannot propose clinical inference.")
                content = propose_clinical_plan(
                    project, entry, pipeline, store, clinical_options, confirm=confirm
                )
                log_tool_result("propose_analysis_plan", "prespecified clinical contract")
                return content

            if confirm:
                proposal_dict = store.load(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_candidates.json",
                )
                if not isinstance(proposal_dict, dict) or proposal_dict.get("confirmed") is True:
                    return fmt_error(
                        "Phase 4 confirmation requires an existing unconfirmed draft. "
                        "Run propose_analysis_plan(confirm=false), review "
                        "phase_04_creative_ideation/greedy_analysis_candidates.md, "
                        "then call propose_analysis_plan(confirm=true)."
                    )

                proposal_dict["confirmed"] = True
                proposal_dict["confirmed_at"] = datetime.now().isoformat()
                proposal_dict["confirmation_mode"] = "confirm_existing_draft"
                json_path = store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_candidates.json",
                    proposal_dict,
                )
                md_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_candidates.md",
                )
                review_json_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_review.json",
                )
                review_md_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_review.md",
                )
                schedule_json_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_execution_schedule.json",
                )
                schedule_md_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_execution_schedule.md",
                )
                enrich_json_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_plan_enrichment.json",
                )
                enrich_md_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_plan_enrichment.md",
                )
                script_path = store.get_path(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_statsmodels_base_analysis.py",
                )
                pipeline.mark_started(PipelinePhase.CREATIVE_IDEATION)
                pipeline.mark_completed(
                    PhaseResult(
                        phase=PipelinePhase.CREATIVE_IDEATION,
                        completed_at=datetime.now(),
                        success=True,
                        artifacts={
                            "greedy_analysis_candidates.json": str(json_path),
                            "greedy_analysis_candidates.md": str(md_path),
                        },
                        user_confirmed=True,
                    )
                )
                project.advance_to(ProjectStatus.CREATIVE_IDEATION)
                persist_project(project)
                log_tool_result("propose_analysis_plan", "confirmed existing Phase 4 draft")
                return _render_greedy_plan_markdown(
                    proposal_dict,
                    artifact_json=str(json_path),
                    artifact_md=str(md_path),
                    plan_locked=pipeline.plan_locked,
                    review_json=str(review_json_path) if review_json_path.exists() else None,
                    review_md=str(review_md_path) if review_md_path.exists() else None,
                    schedule_json=str(schedule_json_path) if schedule_json_path.exists() else None,
                    schedule_md=str(schedule_md_path) if schedule_md_path.exists() else None,
                    enrich_json=str(enrich_json_path) if enrich_json_path.exists() else None,
                    enrich_md=str(enrich_md_path) if enrich_md_path.exists() else None,
                    script_path=str(script_path) if script_path.exists() else None,
                )

            use_case = ProposeAnalysisPlanUseCase()
            proposal = use_case.execute(
                entry.dataset,
                research_question=project.research_question or "",
                max_analyses=max_analyses,
                enrich_rounds=enrich_rounds,
                include_advanced=include_advanced,
                include_visualizations=include_visualizations,
            )

            proposal_dict = proposal.to_dict()
            proposal_dict["confirmed"] = confirm
            json_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_analysis_candidates.json",
                proposal_dict,
            )
            review_dict = proposal_dict.get("review") or {}
            review_json_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_analysis_review.json",
                review_dict,
            )
            review_md_content = _render_methodology_review_markdown(review_dict)
            review_md_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_analysis_review.md",
                review_md_content,
            )
            schedule = proposal_dict.get("execution_schedule", [])
            schedule_json_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_execution_schedule.json",
                schedule,
            )
            schedule_md_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_execution_schedule.md",
                _render_execution_schedule_markdown(schedule),
            )
            enrichment_rounds_payload = proposal_dict.get("enrichment_rounds", [])
            enrich_json_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_plan_enrichment.json",
                enrichment_rounds_payload,
            )
            enrich_md_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_plan_enrichment.md",
                _render_plan_enrichment_markdown(enrichment_rounds_payload),
            )
            from rde.domain.services.autonomous_eda_planner import AutonomousEDAPlanner

            planner = AutonomousEDAPlanner()
            script_content = planner.build_statsmodels_analysis_script(
                entry.dataset,
                list(proposal.plan_blueprint),
                proposal.execution_schedule,
                research_question=project.research_question or "",
            )
            script_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_statsmodels_base_analysis.py",
                script_content,
            )
            content = _render_greedy_plan_markdown(
                proposal_dict,
                artifact_json=str(json_path),
                artifact_md=str(
                    store.get_path(
                        PipelinePhase.CREATIVE_IDEATION,
                        "greedy_analysis_candidates.md",
                    )
                ),
                plan_locked=pipeline.plan_locked,
                review_json=str(review_json_path),
                review_md=str(review_md_path),
                schedule_json=str(schedule_json_path),
                schedule_md=str(schedule_md_path),
                enrich_json=str(enrich_json_path),
                enrich_md=str(enrich_md_path),
                script_path=str(script_path),
            )
            md_path = store.save(
                PipelinePhase.CREATIVE_IDEATION,
                "greedy_analysis_candidates.md",
                content,
            )
            pipeline.mark_started(PipelinePhase.CREATIVE_IDEATION)
            pipeline.mark_completed(
                PhaseResult(
                    phase=PipelinePhase.CREATIVE_IDEATION,
                    completed_at=datetime.now(),
                    success=True,
                    artifacts={
                        "greedy_analysis_candidates.json": str(json_path),
                        "greedy_analysis_candidates.md": str(md_path),
                    },
                    user_confirmed=confirm,
                )
            )
            project.advance_to(ProjectStatus.CREATIVE_IDEATION)
            persist_project(project)

            log_tool_result(
                "propose_analysis_plan",
                f"{len(proposal.selected)} selected from {proposal.candidate_pool_size} candidates",
            )
            return _render_greedy_plan_markdown(
                proposal_dict,
                artifact_json=str(json_path),
                artifact_md=str(md_path),
                plan_locked=pipeline.plan_locked,
                review_json=str(review_json_path),
                review_md=str(review_md_path),
                schedule_json=str(schedule_json_path),
                schedule_md=str(schedule_md_path),
                enrich_json=str(enrich_json_path),
                enrich_md=str(enrich_md_path),
                script_path=str(script_path),
            )

        except Exception as e:
            log_tool_error("propose_analysis_plan", e)
            return fmt_error(f"計畫提案失敗: {e}")

    @server.tool()
    def register_analysis_plan(
        project_id: str | None = None,
        analyses: list[dict[str, Any]] | None = None,
        alpha: float = 0.05,
        missing_strategy: str = "listwise",
        multiple_comparison_method: str = "bonferroni",
        allow_methodology_override: bool = False,
        confirm: bool = False,
        expected_review_sha256: str | None = None,
        analysis_engine: str = "local",
        expected_expansion_sha256: str | None = None,
    ) -> str:
        """註冊分析計畫（Phase 6 — Plan Registration）。

        ⚠️ 確認後計畫將被鎖定 (H-007)，後續偏離會自動偵測並記錄。
        每項分析需指定 type、variables、rationale。

        Args:
            project_id: 專案 ID（可選，預設使用當前專案）
            analyses: 計畫分析項目清單，每項必須含 type 和 variables，如 [{"type": "compare_groups", "variables": ["sofa_score"], "rationale": "比較兩組 SOFA"}]
            alpha: 顯著水準 α，如 0.05、0.01（預設 0.05）
            missing_strategy: 缺失值處理策略: listwise（預設）、pairwise；不隱含補值
            multiple_comparison_method: 同次結果比較家族校正: bonferroni（預設）、holm、fdr (BH)；單一 weighting 契約必須 none
            allow_methodology_override: 若 plan 明顯低於方法學最低覆蓋要求，是否仍強制允許鎖定（預設 false）
            confirm: false 回傳有限 OLS/兩組配套的唯讀 exact review；true 才會鎖定
            expected_review_sha256: 新證據契約必須傳入 readonly review 的 portable SHA；重新核對相同來源內容、角色、計畫與政策後才鎖定。未傳沿用舊通用契約，不能當新政策的 fallback
            analysis_engine: 可委派的進階分析要用的引擎: local（預設）或 automl-stat-mcp；鎖定後不會自動更換
            expected_expansion_sha256: 審查要補入分析時不會鎖定，會先回傳完整清單和 SHA；使用者確認後，用相同參數加上這個 SHA 重新呼叫
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_project_context,
            ensure_phase_ready,
            ensure_dataset,
        )
        from rde.interface.mcp.tools._shared.project_context import persist_project
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "register_analysis_plan",
            {
                "alpha": alpha,
                "missing_strategy": missing_strategy,
                "allow_methodology_override": allow_methodology_override,
                "analysis_engine": analysis_engine,
            },
        )

        from rde.infrastructure.adapters.analysis_delegator import ANALYSIS_ENGINES

        if analysis_engine not in ANALYSIS_ENGINES:
            return fmt_error(
                f"analysis_engine 必須是 {' 或 '.join(ANALYSIS_ENGINES)}。",
                code="INVALID_ANALYSIS_ENGINE",
            )

        ok, msg, project = ensure_project_context(project_id)
        if not ok:
            return fmt_error(msg)
        assert project is not None

        if not confirm:
            from ._shared.generic_evidence import preflight

            dataset_ok, dataset_msg, dataset_entry = ensure_dataset(project=project)
            if not dataset_ok:
                return fmt_error(dataset_msg)
            try:
                return json.dumps(
                    preflight(
                        project,
                        dataset_entry,
                        analyses,
                        alpha=alpha,
                        missing_strategy=missing_strategy,
                        multiple_comparison_method=multiple_comparison_method,
                    ),
                    ensure_ascii=False,
                )
            except (ValueError, TypeError, KeyError, OSError) as error:
                return fmt_error(f"Exact plan review failed: {error}")

        try:
            from datetime import datetime
            from rde.application.session import get_session
            from rde.application.pipeline import PipelinePhase, PhaseResult
            from rde.domain.models.project import ProjectStatus
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            from rde.domain.services.analysis_policy import validate_policy

            from rde.interface.mcp.tools.descriptive_tools import planned_descriptive

            descriptive_spec = planned_descriptive(analyses)
            scope = (
                ArtifactStore(project.artifacts_dir).load(
                    PipelinePhase.CONCEPT_ALIGNMENT, "variable_roles.json"
                )
                or {}
            )
            if scope.get("analysis_scope") == "descriptive" and descriptive_spec is None:
                return fmt_error(
                    "Descriptive concept scope requires a descriptive-only plan; revise the concept before inference"
                )
            single_clinical = (
                isinstance(analyses, list)
                and len(analyses) == 1
                and isinstance(analyses[0], dict)
                and analyses[0].get("type") == "run_clinical_study"
                and isinstance(analyses[0].get("execution_arguments"), dict)
                and isinstance(analyses[0]["execution_arguments"].get("clinical_options"), dict)
            )
            clinical_family = (
                analyses[0]["execution_arguments"]["clinical_options"].get("family")
                if single_clinical
                else None
            )
            if clinical_family == "imputation":
                # This policy is restricted to the one fully typed clinical bundle;
                # generic EDA must never interpret this as implicit cleaning.
                if (
                    not math.isfinite(alpha)
                    or not 0 < alpha < 1
                    or missing_strategy != "multiple_imputation"
                    or multiple_comparison_method != "none"
                ):
                    raise ValueError(
                        "Imputation clinical plans require explicit multiple_imputation and multiplicity=none; alpha must be finite in (0,1)."
                    )
            elif clinical_family == "noninferiority":
                if (
                    not math.isfinite(alpha)
                    or not 0 < alpha < 0.5
                    or missing_strategy != "listwise"
                    or multiple_comparison_method != "none"
                ):
                    raise ValueError(
                        "Noninferiority plans require single one-sided alpha in (0,.5), missing_strategy=listwise and multiplicity=none; no two-sided interval policy substitution."
                    )
            else:
                validate_policy(
                    alpha,
                    missing_strategy,
                    multiple_comparison_method,
                    single_contrast=clinical_family
                    in {"weighting", "stratified", "matching", "target_trial"}
                    or descriptive_spec is not None,
                )

            session = get_session()
            pipeline = session.get_pipeline(project.id)
            store = ArtifactStore(project.artifacts_dir)

            if pipeline.plan_locked:
                return fmt_error(
                    "分析計畫已鎖定 (H-007)，無法修改。",
                    suggestion="偏離計畫請使用 `log_deviation()`。",
                )

            from rde.interface.mcp.tools.clinical_proposal import check_registered_clinical_proposal

            phase4_proposal = store.load(
                PipelinePhase.CREATIVE_IDEATION, "greedy_analysis_candidates.json"
            )
            if (
                isinstance(phase4_proposal, dict)
                and phase4_proposal.get("strategy") == "prespecified_clinical_contract"
            ):
                proposal_dataset_ok, _, proposal_dataset = ensure_dataset(project=project)
                check_registered_clinical_proposal(
                    phase4_proposal,
                    analyses,
                    dataset_id=proposal_dataset.dataset.id
                    if proposal_dataset_ok and proposal_dataset is not None
                    else None,
                )

            can_review_plan, review_gate_reason = pipeline.can_execute(
                PipelinePhase.PLAN_COMPLETENESS_REVIEW
            )
            if not can_review_plan and not (
                descriptive_spec is not None
                and pipeline.can_execute(PipelinePhase.CREATIVE_IDEATION)[0]
            ):
                return fmt_error(
                    review_gate_reason,
                    suggestion=(
                        "Run `propose_analysis_plan(confirm=true)` first so Phase 4 "
                        "creative ideation is explicit and user-confirmed."
                    ),
                )

            if not analyses:
                analyses = []

            if PipelinePhase.CREATIVE_IDEATION not in pipeline.completed_phases:
                can_create_phase4, reason = pipeline.can_execute(PipelinePhase.CREATIVE_IDEATION)
                if not can_create_phase4:
                    return fmt_error(reason)
                schedule_preview: list[dict[str, Any]] = []
                phase4_payload = {
                    "source": "register_analysis_plan",
                    "confirmed": confirm,
                    "strategy": "user_supplied_plan",
                    "candidate_pool_size": len(analyses),
                    "selected": analyses,
                    "plan_blueprint": analyses,
                    "execution_schedule": schedule_preview,
                    "warnings": [
                        "Phase 4 was completed from analyses supplied to register_analysis_plan()."
                    ],
                }
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_candidates.json",
                    phase4_payload,
                )
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_candidates.md",
                    "# User-Supplied Analysis Blueprint\n\n"
                    "Phase 4 was completed from analyses supplied to register_analysis_plan().",
                )
                store.save(PipelinePhase.CREATIVE_IDEATION, "greedy_analysis_review.json", {})
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_analysis_review.md",
                    "# Plan Methodology Review\n\nPending Phase 5 review.",
                )
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_execution_schedule.json",
                    schedule_preview,
                )
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_execution_schedule.md",
                    _render_execution_schedule_markdown(schedule_preview),
                )
                store.save(PipelinePhase.CREATIVE_IDEATION, "greedy_plan_enrichment.json", [])
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_plan_enrichment.md",
                    _render_plan_enrichment_markdown([]),
                )
                store.save(
                    PipelinePhase.CREATIVE_IDEATION,
                    "greedy_statsmodels_base_analysis.py",
                    "# User-supplied plan; no Phase 4 generated script was available.\n",
                )
                pipeline.mark_started(PipelinePhase.CREATIVE_IDEATION)
                pipeline.mark_completed(
                    PhaseResult(
                        phase=PipelinePhase.CREATIVE_IDEATION,
                        completed_at=datetime.now(),
                        success=True,
                        artifacts={"greedy_analysis_candidates.json": ""},
                        user_confirmed=True,
                    )
                )
                project.advance_to(ProjectStatus.CREATIVE_IDEATION)
                persist_project(project)

            ok, msg, project, _ = ensure_phase_ready(
                PipelinePhase.PLAN_COMPLETENESS_REVIEW, project_id=project.id
            )
            if not ok:
                return fmt_error(msg)
            assert project is not None

            # Validate analysis entries schema
            validation_errors: list[str] = []
            VALID_ANALYSIS_TYPES = {
                "compare_groups",
                "analyze_variable",
                "correlation_matrix",
                "generate_table_one",
                "run_advanced_analysis",
                "run_prediction_study",
                "run_clinical_study",
                "run_descriptive_study",
                "run_repeated_measures",
                "propensity_score",
                "survival_analysis",
                "roc_auc",
                "logistic_regression",
                "multiple_regression",
                "descriptive",
                "univariate",
                "table_one",
                "visualization",
            }
            for i, entry in enumerate(analyses):
                if not isinstance(entry, dict):
                    validation_errors.append(f"  #{i}: 必須是字典，收到 {type(entry).__name__}")
                    continue
                if "type" not in entry:
                    validation_errors.append(f"  #{i}: 缺少必填欄位 'type'")
                else:
                    entry_type = str(entry["type"]).lower().replace("-", "_").replace(" ", "_")
                    if entry_type not in VALID_ANALYSIS_TYPES:
                        validation_errors.append(
                            f"  #{i}: 未知分析類型 '{entry['type']}'。"
                            f"支援: {', '.join(sorted(VALID_ANALYSIS_TYPES))}"
                        )
                if "variables" not in entry and "type" in entry:
                    validation_errors.append(
                        f"  #{i} ({entry.get('type', '?')}): 建議指定 'variables' 以啟用自動偏離偵測"
                    )

            if validation_errors:
                return fmt_error(
                    f"分析計畫驗證失敗 ({len(validation_errors)} 個問題):",
                    "\n".join(validation_errors),
                    "每項分析應含 type (必填)、variables (建議)、rationale (選填)。",
                )

            from rde.interface.mcp.tools._shared.repeated_readiness import repeated_spec

            try:
                repeated_contract = repeated_spec(analyses)
                if repeated_contract and (
                    alpha != repeated_contract["test"]["alpha"]
                    or missing_strategy != "listwise"
                    or multiple_comparison_method != "bonferroni"
                ):
                    raise ValueError(
                        "Repeated plans require matching alpha, listwise omnibus cases and Bonferroni post-hoc correction."
                    )
            except (ValueError, TypeError, KeyError) as error:
                return fmt_error(f"Invalid repeated specification: {error}")

            prediction_entries = [
                entry for entry in analyses if entry.get("type") == "run_prediction_study"
            ]
            prediction_only = bool(prediction_entries)
            if prediction_only:
                from rde.interface.mcp.tools.prediction_tools import planned_spec

                if len(analyses) != 1:
                    return fmt_error(
                        "Prediction plans contain exactly one prediction study; do not mix full-data inferential analyses into held-out validation."
                    )
                try:
                    prediction_spec = planned_spec(prediction_entries[0])
                    expected_columns = {
                        prediction_spec.target,
                        *prediction_spec.predictors,
                        *[
                            v
                            for v in [
                                prediction_spec.subject_variable,
                                prediction_spec.time_variable,
                            ]
                            if v
                        ],
                    }
                    if set(prediction_entries[0]["variables"]) != expected_columns:
                        raise ValueError(
                            "Prediction plan variables must exactly enumerate target, predictors and split keys."
                        )
                except (ValueError, TypeError, KeyError) as error:
                    return fmt_error(f"Invalid prediction specification: {error}")

            clinical_entries = [e for e in analyses if e.get("type") == "run_clinical_study"]
            if clinical_entries:
                from rde.interface.mcp.tools.clinical_tools import planned_clinical_spec

                try:
                    if len(analyses) != 1:
                        raise ValueError("Clinical plans require one complete study bundle.")
                    clinical_spec = planned_clinical_spec(clinical_entries[0])
                    if set(clinical_entries[0].get("variables", [])) != set(
                        clinical_spec.variables()
                    ):
                        raise ValueError(
                            "Clinical plan variables must exactly enumerate all analysis roles."
                        )
                    clinical_multiplicity = (
                        clinical_spec.multiplicity
                        if clinical_spec.family in {"comparison", "repeated"}
                        else "none"
                        if clinical_spec.family
                        in {
                            "weighting",
                            "stratified",
                            "imputation",
                            "noninferiority",
                            "matching",
                            "target_trial",
                        }
                        else "holm"
                    )
                    if clinical_spec.family == "noninferiority" and (
                        abs(alpha - clinical_spec.one_sided_alpha) > 1e-12
                        or abs(clinical_spec.confidence_level - (1 - alpha)) > 1e-12
                    ):
                        raise ValueError(
                            "Noninferiority requires top alpha=one_sided_alpha=1-confidence_level; confidence_level is a ONE-SIDED lower bound, never a two-sided interval setting."
                        )
                    clinical_missing = (
                        "multiple_imputation"
                        if clinical_spec.family == "imputation"
                        else "listwise"
                    )
                    if (
                        abs(alpha - (1 - clinical_spec.confidence_level)) > 1e-12
                        or missing_strategy != clinical_missing
                        or multiple_comparison_method != clinical_multiplicity
                    ):
                        raise ValueError(
                            f"Clinical studies require matching alpha, {clinical_missing} cases and the {clinical_multiplicity} plan setting; family-specific uncertainty remains explicit."
                        )
                except (ValueError, TypeError, KeyError) as error:
                    return fmt_error(f"Invalid clinical specification: {error}")

            methodology_review_dict: dict[str, Any] | None = None
            execution_schedule: list[dict[str, Any]] = []
            dataset_ok, _, dataset_entry = ensure_dataset(project=project)
            dataset = dataset_entry.dataset if dataset_ok and dataset_entry is not None else None
            generic_review = None
            if expected_review_sha256 is not None:
                if (
                    clinical_entries
                    or prediction_only
                    or repeated_contract is not None
                    or descriptive_spec is not None
                ):
                    return fmt_error(
                        "The finite generic evidence review cannot replace a typed family contract"
                    )
                from ._shared.generic_evidence import preflight

                if not dataset_ok:
                    return fmt_error(
                        "An exact loaded dataset is required for generic evidence approval"
                    )
                generic_review = preflight(
                    project,
                    dataset_entry,
                    analyses,
                    alpha=alpha,
                    missing_strategy=missing_strategy,
                    multiple_comparison_method=multiple_comparison_method,
                )
                if not generic_review["can_lock"]:
                    return fmt_error(
                        "Generic evidence review cannot lock", "\n".join(generic_review["errors"])
                    )
                if generic_review["review_sha256"] != expected_review_sha256:
                    return fmt_error(
                        "GENERIC_REVIEW_STALE: source content, schema, roles, exact plan or evidence policy differs from the approved review"
                    )
            clinical_source_pin = None
            if clinical_entries:
                from ._shared.target_trial_replay import source_identity

                try:
                    if dataset is None:
                        raise ValueError("The exact clinical dataset is required before locking.")
                    clinical_source_pin = source_identity(dataset_entry)
                except (ValueError, TypeError, KeyError, OSError) as error:
                    return fmt_error(f"Clinical source review failed: {error}")
            target_trial_pin = None
            if clinical_entries and clinical_spec.family == "target_trial":
                from rde.infrastructure.clinical.target_trial_source import (
                    validate_target_trial_source,
                )
                from rde.infrastructure.clinical.target_trial_study import persist_source_check

                if dataset is None:
                    return fmt_error(
                        "TTE_PREPARED_REQUIRED: the exact imported prepared dataset is required before locking."
                    )
                try:
                    source_check = validate_target_trial_source(
                        project,
                        dataset.metadata,
                        dataset_entry.dataframe,
                        clinical_spec.weighting,
                        clinical_spec.protocol,
                    )
                    artifact = persist_source_check(
                        source_check,
                        store.get_path(PipelinePhase.PLAN_REGISTRATION, "unused").parent,
                        project.output_dir,
                    )
                    target_trial_pin = {
                        "receipt_sha256": source_check["receipt_sha256"],
                        "artifact": artifact,
                    }
                except (ValueError, TypeError, KeyError, OSError) as error:
                    return fmt_error(f"Target-trial source review failed: {error}")
            planner = None
            auto_expanded_labels: list[str] = []
            expansion_sha256: str | None = None
            if (
                dataset is not None
                and not prediction_only
                and repeated_contract is None
                and not clinical_entries
                and descriptive_spec is None
            ):
                from rde.domain.services.autonomous_eda_planner import AutonomousEDAPlanner

                planner = AutonomousEDAPlanner()

                def _planned_count(entries: list[dict[str, Any]]) -> int:
                    return len(
                        [
                            entry
                            for entry in entries
                            if isinstance(entry, dict)
                            and str(entry.get("type", "")).lower() != "visualization"
                        ]
                    )

                review = planner.review_registered_plan(
                    dataset,
                    analyses,
                    include_advanced=True,
                    max_analyses=_planned_count(analyses),
                    evidence_policy=generic_review is not None,
                )
                if review.status == "needs_override" and not allow_methodology_override:
                    proposal = planner.propose(
                        dataset,
                        research_question=project.research_question or "",
                        max_analyses=max(
                            _planned_count(analyses), review.recommended_analysis_floor
                        ),
                        include_advanced=True,
                        include_visualizations=True,
                    )
                    requested_analyses = analyses
                    analyses, auto_expanded_labels = _merge_methodology_expansion(
                        analyses,
                        list(proposal.plan_blueprint),
                    )
                    review = planner.review_registered_plan(
                        dataset,
                        analyses,
                        include_advanced=True,
                        max_analyses=_planned_count(analyses),
                    )
                    if review.status == "needs_override":
                        methodology_review_dict = review.to_dict()
                        return fmt_error(
                            "分析計畫方法學審查未通過。",
                            _render_methodology_review_markdown(methodology_review_dict),
                            "先使用 `propose_analysis_plan()` 生成 reviewed blueprint，或以 `allow_methodology_override=true` 明示覆蓋。",
                        )
                    if auto_expanded_labels:
                        # The user confirmed only the requested analyses.
                        expansion = {
                            "project_id": project.id,
                            "dataset_id": dataset.id,
                            "requested_analyses": requested_analyses,
                            "expanded_analyses": analyses,
                            "alpha": alpha,
                            "missing_strategy": missing_strategy,
                            "multiple_comparison_method": multiple_comparison_method,
                            "analysis_engine": analysis_engine,
                        }
                        expansion_sha256 = _expansion_sha256(expansion)
                        if expected_expansion_sha256 != expansion_sha256:
                            store.save(
                                PipelinePhase.PLAN_COMPLETENESS_REVIEW,
                                "analysis_plan_expansion.json",
                                {
                                    **expansion,
                                    "expansion_sha256": expansion_sha256,
                                    "status": "awaiting_user_confirmation",
                                },
                            )
                            added = analyses[len(requested_analyses) :]
                            return fmt_error(
                                "計畫尚未鎖定：方法學審查要補入分析，需要使用者確認。",
                                "補入項目:\n"
                                + json.dumps(added, ensure_ascii=False, indent=2, default=str)
                                + f"\n\nexpansion_sha256: {expansion_sha256}\n"
                                "完整內容: analysis_plan_expansion.json",
                                "讓使用者檢視補入項目。同意後，用相同參數加上 "
                                f'expected_expansion_sha256="{expansion_sha256}" 重新呼叫；'
                                "不同意就修改 analyses，或經使用者同意後使用 "
                                "allow_methodology_override=true。",
                                code="PLAN_EXPANSION_CONFIRMATION_REQUIRED",
                            )
                methodology_review_dict = review.to_dict()
            if expected_expansion_sha256 is not None and expansion_sha256 is None:
                return fmt_error(
                    "計畫尚未鎖定：這次沒有需要確認的補入項目，expected_expansion_sha256 已不適用。",
                    suggestion="重新檢視目前的計畫，再移除 expected_expansion_sha256 後呼叫。",
                    code="PLAN_EXPANSION_STALE",
                )
            if planner is None:
                from rde.domain.services.autonomous_eda_planner import AutonomousEDAPlanner

                planner = AutonomousEDAPlanner()
            execution_schedule = [
                step.to_dict() for step in planner.build_execution_schedule(analyses)
            ]
            script_dataset = dataset
            script_content = (
                planner.build_statsmodels_analysis_script(
                    script_dataset,
                    analyses,
                    planner.build_execution_schedule(analyses),
                    research_question=project.research_question or "",
                )
                if script_dataset is not None
                else "# No dataset available; statsmodels base analysis script was not generated.\n"
            )

            if prediction_only:
                methodology_review_dict = {
                    "status": "pass",
                    "scope": "prediction_specification_review",
                    "completeness_tier": "prediction_validation",
                    "recommended_analysis_floor": 1,
                    "academic_analysis_target": 1,
                    "production_analysis_target": 1,
                    "final_analysis_count": 1,
                    "checks": [{"name": "prespecified_prediction_contract", "passed": True}],
                    "warnings": [
                        "This validates the prespecified software contract, not clinical sample size, predictor timing or model applicability. Train/validation separation and actual performance are checked after execution."
                    ],
                }
                execution_schedule = [
                    {
                        "order": 1,
                        "step_id": "run_prediction_study",
                        "stage": "prediction_validation",
                        "tool_name": "run_prediction_study",
                        "analysis_label": "run_prediction_study",
                        "variables": prediction_entries[0]["variables"],
                        "depends_on": [],
                        "rationale": "Split before fitting; all preprocessing and model selection remain inside training folds.",
                    }
                ]
                script_content = "# Execute run_prediction_study through RDE MCP with the locked prediction_options.\n# No full-dataset cleaning, imputation, predictor screening or statsmodels fit precedes the split.\n"

            if clinical_entries:
                methodology_review_dict = dict(
                    status="pass",
                    scope="clinical_specification_review",
                    completeness_tier="clinical_study",
                    recommended_analysis_floor=1,
                    academic_analysis_target=1,
                    production_analysis_target=1,
                    final_analysis_count=1,
                    checks=[dict(name="prespecified_clinical_contract", passed=True)],
                    warnings=[
                        "Software contract reviewed only; source coding, clinical eligibility, sampling, pairing and family-specific assumptions require researcher review. Numerical evidence is checked after execution."
                    ],
                )
                execution_schedule = [
                    dict(
                        order=1,
                        step_id="run_clinical_study",
                        stage="clinical_study",
                        tool_name="run_clinical_study",
                        analysis_label="run_clinical_study",
                        variables=clinical_entries[0]["variables"],
                        depends_on=[],
                        rationale="Exact clinical definitions and family-specific population/missing-data policy; no automatic method expansion.",
                    )
                ]
                script_content = "# Execute run_clinical_study through RDE MCP with the locked clinical_options.\n"

            if descriptive_spec is not None:
                if missing_strategy != "pairwise" or multiple_comparison_method != "none":
                    return fmt_error(
                        "Descriptive plans require per-column (pairwise) missing policy and no multiplicity"
                    )
                methodology_review_dict = dict(
                    status="pass",
                    scope="observed_rows_only",
                    completeness_tier="descriptive_only",
                    recommended_analysis_floor=1,
                    academic_analysis_target=1,
                    production_analysis_target=1,
                    final_analysis_count=1,
                    checks=[dict(name="no_inferential_expansion", passed=True)],
                    warnings=[
                        "Descriptive scope only; no independence, design or clinical validity established."
                    ],
                )
                execution_schedule = [
                    dict(
                        order=1,
                        step_id="run_descriptive_study",
                        stage="descriptive",
                        tool_name="run_descriptive_study",
                        analysis_label="run_descriptive_study",
                        variables=descriptive_spec["columns"],
                        depends_on=[],
                        rationale="Observed rows without inference",
                    )
                ]
                script_content = (
                    "# Execute only run_descriptive_study via RDE MCP. No inferential expansion.\n"
                )

            if repeated_contract is not None:
                methodology_review_dict = {
                    "status": "pass",
                    "scope": "repeated_specification_review",
                    "completeness_tier": "repeated_measurement",
                    "recommended_analysis_floor": 1,
                    "academic_analysis_target": 1,
                    "production_analysis_target": 1,
                    "final_analysis_count": 2,
                    "checks": [{"name": "prespecified_repeated_contract", "passed": True}],
                    "warnings": [
                        "Only the specified within-subject comparison is reviewed. Subject uniqueness, actual case sets, numerical estimates, post-hoc family and figure integrity are checked after execution. No treatment effect or sample-size adequacy is certified."
                    ],
                }
                script_content = "# Execute the locked repeated-measures test and complete-case figure through RDE MCP. No independent-sample model is substituted.\n"

            plan = {
                "project_id": project.id,
                "research_question": project.research_question,
                "alpha": alpha,
                "missing_strategy": missing_strategy,
                "multiple_comparison_method": multiple_comparison_method,
                "analysis_engine": analysis_engine,
                "analyses": analyses,
                "execution_schedule": execution_schedule,
                "created_at": datetime.now().isoformat(),
                "locked": True,
            }
            if expansion_sha256 is not None:
                plan["methodology_expansion"] = {
                    "confirmed_sha256": expansion_sha256,
                    "added": auto_expanded_labels,
                }
            if generic_review is not None:
                from ._shared.generic_evidence import freeze_review

                plan["generic_evidence_contract"] = freeze_review(project, generic_review)
            if target_trial_pin is not None:
                plan["target_trial_source_check"] = target_trial_pin
            if clinical_source_pin is not None:
                plan["clinical_source_identity"] = clinical_source_pin
            from rde.interface.mcp.research_execution import preserve_execution_binding

            plan = preserve_execution_binding(project, plan)

            if methodology_review_dict is None:
                methodology_review_dict = {
                    "status": "not_run",
                    "recommended_analysis_floor": 0,
                    "academic_analysis_target": 0,
                    "production_analysis_target": 0,
                    "completeness_tier": "unknown",
                    "candidate_pool_size": 0,
                    "requested_analysis_budget": len(analyses),
                    "soft_analysis_budget": len(analyses),
                    "draft_analysis_count": len(analyses),
                    "final_analysis_count": len(analyses),
                    "checks": [],
                    "warnings": ["No dataset was available for methodology review."],
                }
            methodology_review_dict["confirmed"] = True
            store.save(
                PipelinePhase.PLAN_COMPLETENESS_REVIEW,
                "analysis_plan_review.json",
                methodology_review_dict,
            )
            store.save(
                PipelinePhase.PLAN_COMPLETENESS_REVIEW,
                "analysis_plan_review.md",
                _render_methodology_review_markdown(methodology_review_dict),
            )
            pipeline.mark_started(PipelinePhase.PLAN_COMPLETENESS_REVIEW)
            pipeline.mark_completed(
                PhaseResult(
                    phase=PipelinePhase.PLAN_COMPLETENESS_REVIEW,
                    completed_at=datetime.now(),
                    success=True,
                    artifacts={"analysis_plan_review.json": "", "analysis_plan_review.md": ""},
                    user_confirmed=True,
                )
            )
            project.advance_to(ProjectStatus.PLAN_COMPLETENESS_REVIEW)

            can_register, register_reason = pipeline.can_execute(PipelinePhase.PLAN_REGISTRATION)
            if not can_register:
                return fmt_error(register_reason)

            store.save(PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml", plan)
            store.save(
                PipelinePhase.PLAN_REGISTRATION,
                "analysis_execution_schedule.json",
                execution_schedule,
            )
            store.save(
                PipelinePhase.PLAN_REGISTRATION,
                "analysis_execution_schedule.md",
                _render_execution_schedule_markdown(execution_schedule),
            )
            store.save(
                PipelinePhase.PLAN_REGISTRATION,
                "analysis_statsmodels_base.py",
                script_content,
            )

            pipeline.mark_started(PipelinePhase.PLAN_REGISTRATION)
            pipeline.mark_completed(
                PhaseResult(
                    phase=PipelinePhase.PLAN_REGISTRATION,
                    completed_at=datetime.now(),
                    success=True,
                    artifacts={"analysis_plan.yaml": ""},
                    user_confirmed=True,
                )
            )
            project.advance_to(ProjectStatus.PLAN_REGISTRATION)
            project.plan_locked = True
            persist_project(project)

            analyses_text = ""
            if analyses:
                analyses_text = "\n**計畫分析項目:**\n"
                for i, a in enumerate(analyses, 1):
                    analyses_text += f"{i}. **{a.get('type', '')}** — {a.get('rationale', '')}\n"
                    if a.get("variables"):
                        analyses_text += f"   變數: {a['variables']}\n"

            log_tool_result("register_analysis_plan", f"{len(analyses)} analyses, locked")

            methodology_text = ""
            if methodology_review_dict is not None:
                methodology_text = (
                    f"- **方法學 review:** {methodology_review_dict.get('status')} "
                    f"(floor={methodology_review_dict.get('recommended_analysis_floor')})\n"
                    f"- **soft budget:** {methodology_review_dict.get('soft_analysis_budget')}\n"
                )

            expansion_text = ""
            if auto_expanded_labels:
                expansion_text = (
                    "- **經確認補入 exploratory branches:** "
                    + ", ".join(auto_expanded_labels)
                    + "\n"
                )

            schedule_text = ""
            if execution_schedule:
                schedule_text = (
                    f"- **Phase 6 schedule steps:** {len(execution_schedule)} "
                    f"(artifact: `analysis_execution_schedule.json`)\n"
                )
            script_text = "- **statsmodels base script:** `analysis_statsmodels_base.py`\n"

            return (
                f"🔒 分析計畫已鎖定 (Phase 6)\n\n"
                f"- **顯著水準 (α):** {alpha}\n"
                f"- **缺失值策略:** {missing_strategy}\n"
                f"- **多重比較校正:** {multiple_comparison_method}\n"
                f"- **進階分析引擎:** {analysis_engine}\n"
                f"- **分析項目數:** {len(analyses)}\n"
                f"{methodology_text}"
                f"{expansion_text}"
                f"{schedule_text}"
                f"{script_text}"
                f"{analyses_text}\n"
                f"⚠️ Phase 6+ 操作偏離此計畫時，必須呼叫 `log_deviation()` 記錄。\n\n"
                f"**下一步:** 使用 `check_readiness()` 執行準備度檢查 (Phase 7)。"
            )

        except Exception as e:
            log_tool_error("register_analysis_plan", e)
            return fmt_error(f"計畫註冊失敗: {e}")

    @server.tool()
    def check_readiness(project_id: str | None = None) -> str:
        """執行探索前準備度檢查（Phase 7）。

        驗證 H-003 (樣本量 ≥10), H-004 (PII), H-007 (計畫已鎖定),
        H-008 (artifact gate), S-001 (常態性提醒), S-005 (缺失模式),
        S-007 (連續解釋因素間的成對相關篩檢，非 VIF)。

        Args:
            project_id: 專案 ID（可選，預設使用當前專案）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_phase_ready,
            ensure_dataset,
        )
        from rde.interface.mcp.tools._shared.project_context import persist_project
        from rde.application.pipeline import PipelinePhase

        log_tool_call("check_readiness", {"project_id": project_id})

        ok, msg, project, _ = ensure_phase_ready(
            PipelinePhase.PRE_EXPLORE_CHECK, project_id=project_id
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None

        try:
            import pandas as pd
            from datetime import datetime
            from rde.application.session import get_session
            from rde.application.pipeline import (
                PipelinePhase,
                PhaseResult,
                REQUIRED_ARTIFACTS,
            )
            from rde.domain.models.project import ProjectStatus
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            session = get_session()
            pipeline = session.get_pipeline(project.id)
            store = ArtifactStore(project.artifacts_dir)
            dataset_ok, dataset_msg, dataset_entry = ensure_dataset(project=project)
            plan_artifact = store.load(PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml") or {}
            from rde.interface.mcp.tools.descriptive_tools import planned_descriptive

            descriptive_only = planned_descriptive(plan_artifact.get("analyses", [])) is not None
            role_artifact = store.load(PipelinePhase.CONCEPT_ALIGNMENT, "variable_roles.json") or {}
            readiness_scope: dict[str, Any] = {
                "source": "unavailable",
                "variables": [],
                "continuous_variables": [],
                "collinearity_variables": [],
                "missing_pattern_variables": [],
                "group_variables": [],
                "missing_from_dataset": [],
                "counts": {},
            }
            if dataset_ok and dataset_entry is not None:
                readiness_scope = _build_readiness_variable_scope(
                    variables=dataset_entry.dataset.variables,
                    plan=plan_artifact if isinstance(plan_artifact, dict) else {},
                    roles=role_artifact if isinstance(role_artifact, dict) else {},
                )

            checks: list[dict[str, Any]] = []
            all_passed = True

            # H-003: Min sample size
            if dataset_ok and dataset_entry is not None:
                n = dataset_entry.dataset.row_count
                passed = n >= 10
                checks.append(
                    {
                        "id": "H-003",
                        "name": "最小樣本量",
                        "passed": passed,
                        "detail": f"n = {n}" + ("" if passed else " (需 ≥ 10)"),
                    }
                )
                if not passed:
                    all_passed = False
            else:
                checks.append(
                    {
                        "id": "H-003",
                        "name": "最小樣本量",
                        "passed": False,
                        "detail": dataset_msg,
                    }
                )
                all_passed = False

            # H-004: PII check
            pii_vars = []
            if dataset_ok and dataset_entry is not None:
                pii_vars = [
                    v.name
                    for v in dataset_entry.dataset.variables
                    if v.is_pii_suspect and not v.extra.get("privacy_action")
                ]
            checks.append(
                {
                    "id": "H-004",
                    "name": "PII 偵測",
                    "passed": len(pii_vars) == 0,
                    "detail": f"疑似 PII: {pii_vars}"
                    if pii_vars
                    else (
                        "已依研究資料保護規格處理；日期保留與未識別資訊仍需核對，不代表匿名認證。"
                        if dataset_ok
                        and dataset_entry.dataset.metadata
                        and dataset_entry.dataset.metadata.privacy
                        else "無 PII"
                    ),
                }
            )
            if pii_vars:
                all_passed = False

            # H-007: Plan locked
            checks.append(
                {
                    "id": "H-007",
                    "name": "分析計畫已鎖定",
                    "passed": pipeline.plan_locked,
                    "detail": "已鎖定" if pipeline.plan_locked else "未鎖定",
                }
            )
            if not pipeline.plan_locked:
                all_passed = False

            # H-008: Artifact gate
            prereq_phases = [
                PipelinePhase.PROJECT_SETUP,
                PipelinePhase.DATA_INTAKE,
                PipelinePhase.SCHEMA_REGISTRY,
                PipelinePhase.CONCEPT_ALIGNMENT,
                PipelinePhase.CREATIVE_IDEATION,
                PipelinePhase.PLAN_COMPLETENESS_REVIEW,
                PipelinePhase.PLAN_REGISTRATION,
            ]
            for phase in prereq_phases:
                required = REQUIRED_ARTIFACTS.get(phase, [])
                missing = [f for f in required if not store.exists(phase, f)]
                passed = len(missing) == 0
                checks.append(
                    {
                        "id": "H-008",
                        "name": f"Artifact Gate: {phase.value}",
                        "passed": passed,
                        "detail": f"缺少: {missing}" if missing else "完整",
                    }
                )
                if not passed:
                    all_passed = False

            if descriptive_only:
                readiness_scope["inference"] = "not_performed"
                checks.append(
                    dict(
                        id="DESCRIPTIVE-SCOPE",
                        name="描述性範圍",
                        passed=True,
                        detail="保留逐欄缺失；不做常態性檢定、缺失機制檢定或共線性篩檢，不推定獨立性。",
                    )
                )

            # S-001: Normality hint
            if dataset_ok and dataset_entry is not None and not descriptive_only:
                df = dataset_entry.dataframe
                continuous = list(readiness_scope.get("continuous_variables", []))
                normality_details: list[str] = []
                normality_limit = 20
                for variable in continuous[:normality_limit]:
                    if variable not in df.columns:
                        continue
                    series = pd.to_numeric(df[variable], errors="coerce").dropna()
                    n_obs = int(series.shape[0])
                    if n_obs < 3:
                        normality_details.append(f"{variable}: n={n_obs} too small")
                        continue
                    if n_obs > 5000:
                        normality_details.append(
                            f"{variable}: n={n_obs} too large for Shapiro preview"
                        )
                        continue
                    try:
                        from scipy import stats

                        _, p_value = stats.shapiro(series)
                        label = "normality plausible" if p_value >= 0.05 else "non-normal"
                        normality_details.append(
                            f"{variable}: Shapiro-Wilk p={p_value:.4g} ({label})"
                        )
                    except Exception as exc:
                        normality_details.append(f"{variable}: normality preview failed ({exc})")
                checks.append(
                    {
                        "id": "S-001",
                        "name": "常態性檢定提醒",
                        "passed": True,
                        "detail": (
                            f"scope={readiness_scope.get('source')}; "
                            f"checked {min(len(continuous), normality_limit)}/{len(continuous)} "
                            "planned continuous variables"
                        ),
                    }
                )
                if normality_details:
                    prefix = checks[-1]["detail"]
                    checks[-1]["detail"] = prefix + "; " + "; ".join(normality_details)

            # S-005: Missing pattern analysis
            if dataset_ok and dataset_entry is not None and not descriptive_only:
                df = dataset_entry.dataframe
                missing_scope = [
                    c
                    for c in readiness_scope.get("missing_pattern_variables", [])
                    if c in df.columns
                ]
                missing_cols = [c for c in missing_scope if df[c].isna().sum() > 0]
                if missing_cols:
                    try:
                        from rde.infrastructure.adapters import ScipyStatisticalEngine

                        engine = ScipyStatisticalEngine()
                        mp = engine.analyze_missing_patterns(
                            df,
                            missing_cols,
                            group_variables=[
                                c
                                for c in readiness_scope.get("group_variables", [])
                                if c in df.columns
                            ],
                        )
                        pattern = mp.get("pattern", "unknown")
                        rec = mp.get("recommendation", "")
                        registered_strategy = str(
                            plan_artifact.get("missing_strategy", "unspecified")
                        )
                        pattern_label = (
                            "MCAR not rejected by heuristic screen (not proven)"
                            if pattern == "MCAR"
                            else str(pattern)
                        )
                        checks.append(
                            {
                                "id": "S-005",
                                "name": "缺失模式分析",
                                "passed": True,
                                "warning": True,
                                "diagnostics": mp,
                                "detail": (
                                    f"scope={readiness_scope.get('source')}; "
                                    f"{len(missing_cols)}/{len(missing_scope)} scoped variables missing. "
                                    f"啟發式判定: {pattern_label}; "
                                    f"registered strategy: {registered_strategy}; 建議: {rec}"
                                ),
                            }
                        )
                    except Exception:
                        checks.append(
                            {
                                "id": "S-005",
                                "name": "缺失模式分析",
                                "passed": True,
                                "detail": (
                                    f"scope={readiness_scope.get('source')}; "
                                    f"{len(missing_cols)}/{len(missing_scope)} scoped variables missing"
                                ),
                            }
                        )
                else:
                    checks.append(
                        {
                            "id": "S-005",
                            "name": "缺失模式分析",
                            "passed": True,
                            "detail": (
                                f"scope={readiness_scope.get('source')}; "
                                f"0/{len(missing_scope)} scoped variables missing"
                            ),
                        }
                    )

            # S-007: Pairwise predictor correlation, not a design-matrix/VIF test.
            if dataset_ok and dataset_entry is not None and not descriptive_only:
                df = dataset_entry.dataframe
                from rde.domain.services.collinearity_checker import check_collinearity

                collinearity_variables = [
                    c for c in readiness_scope.get("collinearity_variables", []) if c in df.columns
                ][:30]
                report = check_collinearity(df, variables=collinearity_variables)
                if report.has_collinearity:
                    checks.append(
                        {
                            "id": "S-007",
                            "name": "因素間相關篩檢",
                            "passed": True,
                            "detail": (
                                f"scope={readiness_scope.get('source')}; "
                                f"checked {len(collinearity_variables)} continuous predictors; "
                                "outcomes excluded; not VIF. "
                                f"⚠️ 高相關: {', '.join(report.format_warnings())}"
                            ),
                        }
                    )
                else:
                    checks.append(
                        {
                            "id": "S-007",
                            "name": "因素間相關篩檢",
                            "passed": True,
                            "detail": (
                                f"scope={readiness_scope.get('source')}; "
                                f"checked {len(collinearity_variables)} continuous predictors; "
                                "outcomes excluded; not VIF. "
                                "未檢出高成對相關；不代表排除多重共線性。"
                            ),
                        }
                    )

            # Save artifact
            checklist = {
                "project_id": project.id,
                "all_passed": all_passed,
                "checks": checks,
                "scope": readiness_scope,
                "checked_at": datetime.now().isoformat(),
            }
            store.save(PipelinePhase.PRE_EXPLORE_CHECK, "readiness_checklist.json", checklist)

            pipeline.mark_started(PipelinePhase.PRE_EXPLORE_CHECK)
            pipeline.mark_completed(
                PhaseResult(
                    phase=PipelinePhase.PRE_EXPLORE_CHECK,
                    completed_at=datetime.now(),
                    success=all_passed,
                    artifacts={"readiness_checklist.json": ""},
                )
            )
            project.advance_to(ProjectStatus.PRE_EXPLORE_CHECK)
            persist_project(project)

            checks_text = "\n".join(
                f"- [{'通過' if check.get('passed') else '未通過'}] "
                f"{check.get('id', '')} {check.get('name', '')}: {check.get('detail', '')}"
                for check in checks
            )

            log_tool_result("check_readiness", f"passed={all_passed}")

            status = "通過，準備就緒，可進入 Phase 8" if all_passed else "未通過，請依檢查結果修正"

            return f"# 準備度檢查 (Phase 7)\n\n{checks_text}\n\n**結果:** {status}"

        except Exception as e:
            log_tool_error("check_readiness", e)
            return fmt_error(f"準備度檢查失敗: {e}")
