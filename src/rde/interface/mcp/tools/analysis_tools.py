"""Analysis Tools — Phase 8 (Execute Exploration).

All Phase 8 tools auto-log decisions (H-009 enforced).
Soft constraints S-001, S-002, S-003, S-004, S-006, S-007, S-008, S-009, S-010 wired.
All tools return markdown strings.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any

from rde.interface.mcp.tools._shared.clinical_scope import ensure_legacy_analysis_allowed


def _inference_policy(project, alpha=None, missing_strategy=None, multiple_comparison_method=None):
    from ._shared.generic_evidence import ensure_current

    ensure_current(project)
    from rde.infrastructure.persistence.artifact_store import ArtifactStore
    from rde.application.pipeline import PipelinePhase
    from rde.domain.services.analysis_policy import validate_policy

    plan = (
        ArtifactStore(project.artifacts_dir).load(
            PipelinePhase.PLAN_REGISTRATION, "analysis_plan.yaml"
        )
        or {}
    )
    policy = {
        "alpha": plan.get("alpha", 0.05) if alpha is None else alpha,
        "missing_strategy": plan.get("missing_strategy", "listwise")
        if missing_strategy is None
        else missing_strategy,
        "multiple_comparison_method": plan.get("multiple_comparison_method", "bonferroni")
        if multiple_comparison_method is None
        else multiple_comparison_method,
    }
    validate_policy(
        policy["alpha"], policy["missing_strategy"], policy["multiple_comparison_method"]
    )
    if plan.get("generic_evidence_contract") is not None and any(
        policy[key] != plan[key] for key in policy
    ):
        raise ValueError(
            "GENERIC_POLICY_SCOPE: caller settings differ from the exact approved plan."
        )
    return policy


def _sanitize_analysis_frame(
    df: Any,
    variables: list[str] | tuple[str, ...],
) -> tuple[Any, list[str], str | None]:
    from rde.domain.services.numeric_plausibility import (
        apply_numeric_plausibility_filters,
        format_plausibility_markdown,
        summarize_plausibility_findings,
    )

    cleaned_df, findings = apply_numeric_plausibility_filters(df, list(variables))
    return (
        cleaned_df,
        format_plausibility_markdown(findings),
        summarize_plausibility_findings(findings),
    )


def _normalize_analysis_type(analysis_type: str) -> str:
    """Normalize analysis type names for filenames and routing summaries."""
    return analysis_type.lower().replace("-", "_").replace(" ", "_")


def _is_direct_analysis_contract(result: Any) -> bool:
    """Identify stats-service /direct/analyze job submission responses."""
    return isinstance(result, dict) and {
        "job_id",
        "job_type",
        "status",
        "message",
        "data_preview",
    }.issubset(result.keys())


def _is_async_job_contract(result: Any) -> bool:
    """Identify generic vendor async job submission responses."""
    return (
        isinstance(result, dict)
        and {
            "job_id",
            "job_type",
            "status",
        }.issubset(result.keys())
        and ("message" in result or "status_message" in result)
    )


def _summarize_advanced_analysis_result(analysis_result: Any) -> str:
    """Create a compact decision-log summary from a raw advanced-analysis payload."""
    if _is_direct_analysis_contract(analysis_result):
        preview = analysis_result.get("data_preview", {})
        return (
            f"job_id={analysis_result.get('job_id')}, "
            f"status={analysis_result.get('status')}, "
            f"rows={preview.get('rows', '?')}, columns={preview.get('columns', '?')}"
        )

    if _is_async_job_contract(analysis_result):
        parts = [
            f"job_id={analysis_result.get('job_id')}",
            f"status={analysis_result.get('status')}",
        ]
        if "progress" in analysis_result:
            parts.append(f"progress={analysis_result.get('progress')}")
        status_message = analysis_result.get("status_message") or analysis_result.get("message")
        if status_message:
            parts.append(f"message={status_message}")
        return ", ".join(parts)

    if isinstance(analysis_result, dict):
        if analysis_result.get("error"):
            return str(analysis_result["error"])
        core_parts: list[str] = []
        for key in ("auc", "power", "nobs", "events"):
            if key in analysis_result:
                core_parts.append(f"{key}={analysis_result[key]}")
        for key, prefix in (("odds_ratios", "OR"), ("hazard_ratios", "HR")):
            values = analysis_result.get(key)
            if isinstance(values, dict):
                for name, value in list(values.items())[:4]:
                    core_parts.append(f"{prefix}.{name}={value}")
        if core_parts:
            return ", ".join(core_parts)
        numeric_parts: list[str] = []
        for key in ("calculation_type", "result", "status", "job_id"):
            if key in analysis_result:
                numeric_parts.append(f"{key}={analysis_result[key]}")
        if numeric_parts:
            return ", ".join(numeric_parts)
        return ", ".join(sorted(analysis_result.keys())[:6])

    return str(analysis_result)


def _unique_phase_artifact_filename(phase_dir: Path, filename: str) -> str:
    """Return filename or a numeric-suffixed variant that does not overwrite."""
    filename = _shorten_artifact_filename(phase_dir, filename)
    candidate = phase_dir / filename
    if not candidate.exists():
        return filename

    path = Path(filename)
    counter = 2
    while True:
        unique_name = f"{path.stem}_{counter}{path.suffix}"
        if not (phase_dir / unique_name).exists():
            return unique_name
        counter += 1


def _shorten_artifact_filename(phase_dir: Path, filename: str) -> str:
    """Keep generated artifact paths portable on Windows.

    Analysis artifact names often include user column names.  A valid filename
    can still fail when the full project path crosses the classic Windows
    MAX_PATH boundary, so shorten the leaf name and add a stable hash.
    """
    path = Path(filename)
    parent = path.parent
    target_dir = phase_dir if str(parent) == "." else phase_dir / parent
    name = path.name
    suffix = path.suffix
    stem = path.stem
    max_path_len = 240
    max_name_len = min(180, max(40, max_path_len - len(str(target_dir.resolve())) - 1))
    full_len = len(str((target_dir / name).resolve()))
    if len(name) <= max_name_len and full_len <= max_path_len:
        return filename

    digest = hashlib.sha1(filename.encode("utf-8")).hexdigest()[:10]
    budget = max(8, max_name_len - len(digest) - len(suffix) - 1)
    short_name = f"{stem[:budget].rstrip('._-')}_{digest}{suffix}"
    if str(parent) == ".":
        return short_name
    return str(parent / short_name)


def _safe_filename_token(value: object, *, fallback: str = "value") -> str:
    token = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or "").strip()).strip("._-")
    return token[:80] if token else fallback


def _project_relative_path(project: Any, path: str | Path) -> str:
    resolved = Path(path).resolve()
    try:
        return resolved.relative_to(Path(project.output_dir).resolve()).as_posix()
    except ValueError:
        return resolved.name


def _variable_type_lookup(dataset: Any) -> dict[str, Any]:
    return {variable.name: variable.variable_type for variable in dataset.variables}


def _plot_type_for_grouped_variable(dataset: Any, variable_name: str) -> str:
    from rde.domain.models.variable import VariableType

    variable_type = _variable_type_lookup(dataset).get(variable_name)
    if variable_type in {VariableType.CONTINUOUS, VariableType.BIOMARKER}:
        return "boxplot"
    return "bar"


def _auto_create_group_comparison_figures(
    *,
    project: Any,
    dataset: Any,
    dataframe: Any,
    outcome_variables: list[str],
    group_variable: str,
) -> tuple[list[dict[str, str]], list[str]]:
    """Create durable local-lite figures for grouped comparisons."""
    from rde.infrastructure.visualization.matplotlib_viz import MatplotlibVisualizer
    from rde.interface.mcp.tools.report_tools import _upsert_visualization_manifest

    figures: list[dict[str, str]] = []
    warnings: list[str] = []
    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)

    for outcome in outcome_variables:
        if outcome == group_variable:
            continue
        if outcome not in dataframe.columns or group_variable not in dataframe.columns:
            continue
        plot_type = _plot_type_for_grouped_variable(dataset, outcome)
        filename = (
            f"{plot_type}_{_safe_filename_token(outcome)}_by_"
            f"{_safe_filename_token(group_variable)}.png"
        )
        output_path = output_dir / filename
        try:
            viz = MatplotlibVisualizer()
            result_path = viz.create_plot(
                data=dataframe,
                plot_type=plot_type,
                variables=[outcome],
                output_path=output_path,
                group_var=group_variable,
            )
            stats_summary = viz.last_annotation_summary
            _upsert_visualization_manifest(
                project,
                plot_type=plot_type,
                variables=[outcome],
                result_path=result_path,
                group_var=group_variable,
                stats_summary=stats_summary,
            )
            figures.append(
                {
                    "path": _project_relative_path(project, result_path),
                    "plot_type": plot_type,
                    "variable": outcome,
                    "group_variable": group_variable,
                }
            )
        except Exception as exc:
            warnings.append(f"{outcome}: {exc}")

    return figures, warnings


def _create_roc_curve_figure(
    *,
    project: Any,
    dataframe: Any,
    target_variable: str,
    score_variable: str,
    analysis_type: str,
) -> dict[str, str] | None:
    import matplotlib.pyplot as plt
    import pandas as pd

    if target_variable not in dataframe.columns or score_variable not in dataframe.columns:
        return None

    working = dataframe[[target_variable, score_variable]].copy().dropna()
    if working.empty:
        return None
    y_raw = working[target_variable]
    if pd.api.types.is_numeric_dtype(y_raw):
        values = sorted(pd.to_numeric(y_raw, errors="coerce").dropna().unique().tolist())
        if len(values) != 2:
            return None
        y = pd.to_numeric(y_raw, errors="coerce").map({values[0]: 0, values[1]: 1})
    else:
        values = sorted(v for v in y_raw.astype(str).dropna().unique().tolist() if v)
        if len(values) != 2:
            return None
        y = y_raw.astype(str).map({values[0]: 0, values[1]: 1})
    scores = pd.to_numeric(working[score_variable], errors="coerce")
    roc = pd.concat([y.rename("target"), scores.rename("score")], axis=1).dropna()
    if roc["target"].nunique() < 2:
        return None

    thresholds = sorted(roc["score"].unique(), reverse=True)
    fpr = [0.0]
    tpr = [0.0]
    positives = float((roc["target"] == 1).sum())
    negatives = float((roc["target"] == 0).sum())
    for threshold in thresholds:
        predicted = roc["score"] >= threshold
        tp = float(((predicted) & (roc["target"] == 1)).sum())
        fp = float(((predicted) & (roc["target"] == 0)).sum())
        tpr.append(tp / positives if positives else 0.0)
        fpr.append(fp / negatives if negatives else 0.0)
    fpr.append(1.0)
    tpr.append(1.0)

    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / (
        f"advanced_{_safe_filename_token(analysis_type)}_"
        f"{_safe_filename_token(target_variable)}_roc.png"
    )
    fig, ax = plt.subplots(figsize=(5.5, 5))
    ax.plot(fpr, tpr, marker="o", linewidth=1.5)
    ax.plot([0, 1], [0, 1], linestyle="--", color="0.5")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title(f"ROC: {target_variable} by {score_variable}")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return {"path": _project_relative_path(project, output_path), "plot_type": "roc_curve"}


def _create_kaplan_meier_figure(
    *,
    project: Any,
    analysis_result: dict[str, Any],
    analysis_type: str,
) -> dict[str, str] | None:
    import matplotlib.pyplot as plt

    def _points(table: list[dict[str, Any]]) -> tuple[list[float], list[float]]:
        times = [0.0]
        survival = [1.0]
        for row in table:
            times.append(float(row.get("time", 0.0)))
            survival.append(float(row.get("survival_probability", 1.0)))
        return times, survival

    strata = analysis_result.get("strata")
    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"advanced_{_safe_filename_token(analysis_type)}_km.png"
    fig, ax = plt.subplots(figsize=(6, 4.5))
    if isinstance(strata, dict) and strata:
        plotted = False
        for label, payload in strata.items():
            table = payload.get("survival_table") if isinstance(payload, dict) else None
            if not isinstance(table, list) or not table:
                continue
            times, survival = _points(table)
            ax.step(times, survival, where="post", label=str(label))
            plotted = True
        if plotted:
            ax.legend(title=str(analysis_result.get("group_variable") or "group"))
    else:
        table = analysis_result.get("survival_table")
        if not isinstance(table, list) or not table:
            plt.close(fig)
            return None
        times, survival = _points(table)
        ax.step(times, survival, where="post")
    ax.set_xlabel(str(analysis_result.get("time_variable") or "time"))
    ax.set_ylabel("Survival probability")
    ax.set_ylim(0, 1.02)
    ax.set_title("Kaplan-Meier local-lite fallback")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return {"path": _project_relative_path(project, output_path), "plot_type": "kaplan_meier"}


def _create_propensity_score_figure(
    *,
    project: Any,
    analysis_result: dict[str, Any],
    analysis_type: str,
) -> dict[str, str] | None:
    import matplotlib.pyplot as plt
    import pandas as pd

    score_rows = analysis_result.get("propensity_scores")
    if not isinstance(score_rows, list) or not score_rows:
        score_rows = analysis_result.get("propensity_scores_sample")
    if not isinstance(score_rows, list) or not score_rows:
        return None

    working = pd.DataFrame(score_rows)
    if not {"treatment", "propensity_score"}.issubset(working.columns):
        return None
    working["treatment"] = pd.to_numeric(working["treatment"], errors="coerce")
    working["propensity_score"] = pd.to_numeric(working["propensity_score"], errors="coerce")
    working = working.dropna(subset=["treatment", "propensity_score"])
    if working.empty or working["treatment"].nunique() < 2:
        return None

    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    treatment_variable = str(analysis_result.get("treatment_variable") or "treatment")
    output_path = output_dir / (
        f"advanced_{_safe_filename_token(analysis_type)}_"
        f"{_safe_filename_token(treatment_variable)}.png"
    )

    fig, ax = plt.subplots(figsize=(6, 4.5))
    for value, label in [(0, "control/other"), (1, "treated/exposed")]:
        scores = working.loc[working["treatment"] == value, "propensity_score"]
        if scores.empty:
            continue
        ax.hist(scores, bins=10, alpha=0.55, density=True, label=label)
    common_support = analysis_result.get("common_support") or {}
    overlap_min = common_support.get("overlap_min")
    overlap_max = common_support.get("overlap_max")
    if overlap_min is not None and overlap_max is not None:
        ax.axvspan(float(overlap_min), float(overlap_max), color="0.85", alpha=0.35)
    ax.set_xlabel("Estimated propensity score")
    ax.set_ylabel("Density")
    ax.set_xlim(0, 1)
    ax.set_title(f"Propensity score overlap: {treatment_variable}")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return {
        "path": _project_relative_path(project, output_path),
        "plot_type": "propensity_score_histogram",
    }


def _create_propensity_love_plot_figure(
    *,
    project: Any,
    analysis_result: dict[str, Any],
    analysis_type: str,
) -> dict[str, str] | None:
    import matplotlib.pyplot as plt
    import pandas as pd

    balance_sets = [
        ("before", analysis_result.get("balance_diagnostics")),
        ("iptw", analysis_result.get("weighted_balance_diagnostics")),
        ("matched", analysis_result.get("matched_balance_diagnostics")),
    ]
    rows: list[dict[str, Any]] = []
    for stage, diagnostics in balance_sets:
        if not isinstance(diagnostics, dict):
            continue
        for covariate, values in diagnostics.items():
            if not isinstance(values, dict):
                continue
            smd = values.get("standardized_mean_difference")
            if smd is None:
                continue
            rows.append(
                {
                    "covariate": str(covariate),
                    "stage": stage,
                    "abs_smd": abs(float(smd)),
                }
            )
    if not rows:
        return None

    working = pd.DataFrame(rows)
    covariates = (
        working.groupby("covariate")["abs_smd"].max().sort_values(ascending=True).index.tolist()
    )
    if not covariates:
        return None
    working["y"] = working["covariate"].map({name: index for index, name in enumerate(covariates)})

    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    treatment_variable = str(analysis_result.get("treatment_variable") or "treatment")
    output_path = output_dir / (
        f"advanced_{_safe_filename_token(analysis_type)}_"
        f"{_safe_filename_token(treatment_variable)}_love.png"
    )

    fig_height = max(4.0, 0.36 * len(covariates) + 1.6)
    fig, ax = plt.subplots(figsize=(7.2, fig_height))
    markers = {"before": "o", "iptw": "s", "matched": "^"}
    labels = {"before": "Before", "iptw": "IPTW", "matched": "Matched"}
    for stage in ("before", "iptw", "matched"):
        subset = working.loc[working["stage"] == stage]
        if subset.empty:
            continue
        ax.scatter(
            subset["abs_smd"],
            subset["y"],
            marker=markers[stage],
            label=labels[stage],
            alpha=0.85,
        )
    ax.axvline(0.1, color="0.35", linestyle="--", linewidth=1)
    ax.set_yticks(range(len(covariates)), covariates)
    ax.set_xlabel("Absolute standardized mean difference")
    ax.set_ylabel("Covariate")
    ax.set_title(f"Propensity balance Love plot: {treatment_variable}")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return {
        "path": _project_relative_path(project, output_path),
        "plot_type": "propensity_love_plot",
    }


def _create_regression_effect_figure(
    *,
    project: Any,
    analysis_result: dict[str, Any],
    analysis_type: str,
) -> dict[str, str] | None:
    """Plot the fitted estimates, never substitute the outcome distribution for a model."""
    import math
    import matplotlib.pyplot as plt

    logistic = isinstance(analysis_result.get("odds_ratios"), dict)
    values = analysis_result.get("odds_ratios" if logistic else "coefficients")
    intervals = analysis_result.get("odds_ratio_ci" if logistic else "coefficient_ci") or {}
    if not isinstance(values, dict):
        return None
    terms = [
        str(term)
        for term, value in values.items()
        if str(term).lower() not in {"const", "intercept"}
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and (not logistic or value > 0)
    ]
    if not terms:
        return None
    target = str(analysis_result.get("target") or "outcome")
    output_dir = Path(project.output_dir) / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / (
        f"advanced_{_safe_filename_token(analysis_type)}_"
        f"{_safe_filename_token(target)}_effects.png"
    )
    fig, ax = plt.subplots(figsize=(7, max(3.2, 0.55 * len(terms) + 1.8)))
    missing_intervals = False
    for index, term in enumerate(terms):
        estimate = float(values[term])
        bounds = intervals.get(term)
        valid = (
            isinstance(bounds, (list, tuple))
            and len(bounds) == 2
            and all(isinstance(b, (int, float)) and math.isfinite(b) for b in bounds)
            and bounds[0] <= estimate <= bounds[1]
            and (not logistic or bounds[0] > 0)
        )
        if valid:
            ax.errorbar(
                estimate,
                index,
                xerr=[[estimate - bounds[0]], [bounds[1] - estimate]],
                fmt="o",
                color="#176b62",
                capsize=4,
            )
        else:
            ax.plot(estimate, index, "o", color="#176b62")
            missing_intervals = True
    ax.axvline(1 if logistic else 0, linestyle="--", color="0.5", linewidth=1)
    if logistic:
        ax.set_xscale("log")
    ax.set_yticks(range(len(terms)), terms)
    ax.invert_yaxis()
    ax.set_xlabel("Adjusted odds ratio (log scale)" if logistic else "Adjusted coefficient")
    level = analysis_result.get("confidence_level")
    interval_label = (
        f"{float(level) * 100:g}% CI" if isinstance(level, (int, float)) else "reported intervals"
    )
    ax.set_title(
        f"{analysis_type}: {target}\nn={analysis_result.get('nobs', '?')}; {interval_label}"
    )
    if missing_intervals:
        fig.text(
            0.5,
            0.01,
            "Intervals unavailable for some terms; points are estimates only.",
            ha="center",
            fontsize=8,
        )
    fig.tight_layout(rect=(0, 0.05 if missing_intervals else 0, 1, 1))
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return {"path": _project_relative_path(project, output_path), "plot_type": "coefficient_plot"}


def _auto_create_advanced_analysis_figures(
    *,
    project: Any,
    dataset: Any,
    dataframe: Any,
    analysis_type: str,
    source: str,
    analysis_result: Any,
    config: dict[str, Any],
) -> tuple[list[dict[str, str]], list[str]]:
    if not str(source).startswith("local-lite"):
        return [], []
    if not isinstance(analysis_result, dict) or analysis_result.get("error"):
        return [], []

    from rde.interface.mcp.tools.report_tools import _upsert_visualization_manifest

    normalized = _normalize_analysis_type(analysis_type)
    figures: list[dict[str, str]] = []
    warnings: list[str] = []
    already_manifested: set[str] = set()

    try:
        figure = None
        target = config.get("target")
        score = config.get("score_variable")
        if normalized in {"logistic_regression", "multiple_regression", "linear_regression", "glm"}:
            figure = _create_regression_effect_figure(
                project=project,
                analysis_result=analysis_result,
                analysis_type=analysis_type,
            )
        elif normalized == "roc_auc" and target and score:
            figure = _create_roc_curve_figure(
                project=project,
                dataframe=dataframe,
                target_variable=str(target),
                score_variable=str(score),
                analysis_type=analysis_type,
            )
        elif normalized in {"survival_analysis", "kaplan_meier", "cox_regression"}:
            figure = _create_kaplan_meier_figure(
                project=project,
                analysis_result=analysis_result,
                analysis_type=analysis_type,
            )
        elif normalized == "propensity_score":
            figure = _create_propensity_score_figure(
                project=project,
                analysis_result=analysis_result,
                analysis_type=analysis_type,
            )
            love_plot = _create_propensity_love_plot_figure(
                project=project,
                analysis_result=analysis_result,
                analysis_type=analysis_type,
            )
            if love_plot is not None:
                figures.append(love_plot)

        if figure is not None:
            figures.append(figure)
        elif target and config.get("group_var"):
            generated, generated_warnings = _auto_create_group_comparison_figures(
                project=project,
                dataset=dataset,
                dataframe=dataframe,
                outcome_variables=[str(target)],
                group_variable=str(config["group_var"]),
            )
            figures.extend(generated)
            warnings.extend(generated_warnings)
            already_manifested.update(figure["path"] for figure in generated)
        elif target and config.get("covariates"):
            first_covariate = next(
                (
                    str(value)
                    for value in config.get("covariates", [])
                    if str(value) in dataframe.columns
                ),
                None,
            )
            if first_covariate and str(target) in dataframe.columns:
                from rde.infrastructure.visualization.matplotlib_viz import MatplotlibVisualizer

                plot_type = (
                    "scatter"
                    if _plot_type_for_grouped_variable(dataset, str(target)) == "boxplot"
                    else "bar"
                )
                variables = (
                    [first_covariate, str(target)] if plot_type == "scatter" else [str(target)]
                )
                output_path = (
                    Path(project.output_dir)
                    / "figures"
                    / f"advanced_{_safe_filename_token(analysis_type)}_{_safe_filename_token(str(target))}.png"
                )
                viz = MatplotlibVisualizer()
                result_path = viz.create_plot(
                    data=dataframe,
                    plot_type=plot_type,
                    variables=variables,
                    output_path=output_path,
                )
                _upsert_visualization_manifest(
                    project,
                    plot_type=plot_type,
                    variables=variables,
                    result_path=result_path,
                    group_var=None,
                    stats_summary=viz.last_annotation_summary,
                )
                figures.append(
                    {"path": _project_relative_path(project, result_path), "plot_type": plot_type}
                )

        for figure in figures:
            if figure.get("path"):
                if figure["path"] in already_manifested:
                    continue
                _upsert_visualization_manifest(
                    project,
                    plot_type=figure.get("plot_type", "advanced"),
                    variables=list(config.get("variables", [])),
                    result_path=str(Path(project.output_dir) / figure["path"]),
                    group_var=config.get("group_var"),
                    stats_summary=None,
                )
    except Exception as exc:
        warnings.append(str(exc))

    return figures, warnings


def _build_advanced_analysis_decision_parameters(
    *,
    analysis_type: str,
    source: str,
    target_variable: str | None,
    group_variable: str | None,
    covariates: list[str] | None,
    time_variable: str | None,
    score_variable: str | None,
    problem_type: str | None,
    endpoint: str | None,
    test_type: str | None,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Build the Phase 8 decision-log parameters for advanced analyses."""
    variables = list(config.get("variables", []))
    if not variables:
        variables = [
            value
            for value in [
                target_variable,
                group_variable,
                time_variable,
                score_variable,
                *(covariates or []),
            ]
            if value
        ]

    parameters: dict[str, Any] = {
        "analysis_type": analysis_type,
        "source": source,
        "target_variable": target_variable,
        "group_variable": group_variable,
        "covariates": covariates or [],
        "time_variable": time_variable,
        "score_variable": score_variable,
        "problem_type": problem_type,
        "endpoint": endpoint,
        "test_type": test_type,
        "variables": list(dict.fromkeys(variables)),
        "config": config,
    }
    return {
        key: value
        for key, value in parameters.items()
        if value is not None or key in {"covariates", "variables", "config"}
    }


def _save_advanced_analysis_artifact(
    project: Any,
    *,
    dataset_id: str,
    analysis_type: str,
    source: str,
    config: dict[str, Any],
    analysis_result: Any,
    delegation: dict[str, Any] | None = None,
) -> Path:
    """Persist Phase 8 advanced analysis payload for audit and reporting."""
    from rde.application.pipeline import PipelinePhase
    from rde.infrastructure.persistence.artifact_store import ArtifactStore

    normalized = _normalize_analysis_type(analysis_type)
    job_id = analysis_result.get("job_id") if isinstance(analysis_result, dict) else None
    job_suffix = f"_{str(job_id).replace('/', '_')}" if job_id else ""
    filename = f"advanced_analysis_{normalized}{job_suffix}.json"

    payload = {
        "dataset_id": dataset_id,
        "analysis_type": analysis_type,
        "normalized_analysis_type": normalized,
        "source": source,
        "config": config,
        "result": analysis_result,
        "result_summary": _summarize_advanced_analysis_result(analysis_result),
        "contract": "direct_analyze"
        if _is_direct_analysis_contract(analysis_result)
        else "job_submission"
        if _is_async_job_contract(analysis_result)
        else "structured_response",
        **({"delegation": delegation} if delegation else {}),
    }

    store = ArtifactStore(project.artifacts_dir)
    filename = _unique_phase_artifact_filename(
        project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value,
        filename,
    )
    return store.save(PipelinePhase.EXECUTE_EXPLORATION, filename, payload)


def _save_advanced_analysis_markdown_artifact(
    project: Any,
    *,
    analysis_type: str,
    analysis_result: Any,
    content: str,
) -> Path:
    """Persist the rendered Phase 8 advanced-analysis markdown for reports/handoff."""
    from rde.application.pipeline import PipelinePhase
    from rde.infrastructure.persistence.artifact_store import ArtifactStore

    normalized = _normalize_analysis_type(analysis_type)
    job_id = analysis_result.get("job_id") if isinstance(analysis_result, dict) else None
    job_suffix = f"_{str(job_id).replace('/', '_')}" if job_id else ""
    filename = f"advanced_analysis_{normalized}{job_suffix}.md"

    store = ArtifactStore(project.artifacts_dir)
    filename = _unique_phase_artifact_filename(
        project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value,
        filename,
    )
    return store.save(PipelinePhase.EXECUTE_EXPLORATION, filename, content)


def _append_nested_markdown(lines: list[str], key: str, value: Any) -> None:
    """Render nested dict/list payloads into readable markdown bullets."""
    if isinstance(value, dict):
        lines.append(f"\n### {key}")
        for sub_key, sub_value in value.items():
            if isinstance(sub_value, (dict, list)):
                lines.append(f"- {sub_key}: {sub_value}")
            elif isinstance(sub_value, float):
                lines.append(f"- {sub_key}: {sub_value:.4f}")
            else:
                lines.append(f"- {sub_key}: {sub_value}")
    elif isinstance(value, list):
        lines.append(f"\n### {key}")
        for item in value[:10]:
            lines.append(f"- {item}")
        if len(value) > 10:
            lines.append(f"- ... 共 {len(value)} 筆")


def _format_advanced_analysis_output(
    *,
    analysis_type: str,
    source: str,
    analysis_result: Any,
    artifact_path: Path | None,
    automl_available: bool,
    exploratory: bool = False,
    source_binding: dict | None = None,
) -> str:
    """Build user-facing markdown for advanced analysis execution."""
    normalized_analysis_type = _normalize_analysis_type(analysis_type)
    if isinstance(analysis_result, dict) and analysis_result.get("error"):
        from rde.interface.mcp.tools._shared import fmt_error

        return fmt_error(
            str(analysis_result["error"]), suggestion=str(analysis_result.get("suggestion", ""))
        )
    from rde.infrastructure.clinical.advanced_report import markdown as advanced_markdown

    readable = advanced_markdown(
        analysis_result,
        exploratory=exploratory,
        source_binding=source_binding,
        artifact_path=artifact_path,
    )
    if readable is not None:
        return readable
    if str(source).startswith("local-clinical"):
        from rde.infrastructure.adapters.clinical_engine import render_clinical_result

        return render_clinical_result(analysis_result)
    lines = [
        f"# 📊 進階分析 — {analysis_type}\n",
        f"**引擎:** {source}",
    ]

    if normalized_analysis_type == "learning_curve_cusum" and isinstance(analysis_result, dict):
        lines.append("\n## 分析設定")
        lines.append(f"- **成功變數:** {analysis_result.get('success_variable', '?')}")
        lines.append(f"- **施打者變數:** {analysis_result.get('operator_variable', '?')}")
        lines.append(f"- **次序變數:** {analysis_result.get('trial_variable', '?')}")
        lines.append(
            f"- **目標成功率:** {float(analysis_result.get('target_success_rate', 0.0)):.1%}"
        )
        lines.append(
            f"- **cohort 成功率:** {float(analysis_result.get('cohort_success_rate', 0.0)):.1%}"
        )
        lines.append(f"- **總試次:** {analysis_result.get('total_trials', '?')}")
        lines.append(f"- **施打者數:** {analysis_result.get('operators_analyzed', '?')}")

        operators = analysis_result.get("operators", [])
        if operators:
            lines.append("\n## 施打者 CUSUM 摘要")
            for operator in operators[:10]:
                lines.append(
                    "- **{operator_id}:** n={n_trials}, success={success_rate:.1%}, final CUSUM={final_cusum:.3f}, "
                    "peak={peak_cusum:.3f} (trial {peak_trial})".format(
                        operator_id=operator.get("operator_id", "?"),
                        n_trials=operator.get("n_trials", "?"),
                        success_rate=float(operator.get("success_rate", 0.0)),
                        final_cusum=float(operator.get("final_cusum", 0.0)),
                        peak_cusum=float(operator.get("peak_cusum", 0.0)),
                        peak_trial=operator.get("peak_trial", "?"),
                    )
                )
            if len(operators) > 10:
                lines.append(f"- ... 共 {len(operators)} 位施打者")

        interpretation = analysis_result.get("interpretation")
        if interpretation:
            lines.append(f"\n**解讀:** {interpretation}")
    elif _is_direct_analysis_contract(analysis_result):
        preview = analysis_result.get("data_preview", {})
        column_names = preview.get("column_names", [])
        sample_rows = preview.get("sample_rows", [])

        lines.append("\n## 工作提交摘要")
        lines.append(f"- **job_id:** {analysis_result.get('job_id')}")
        lines.append(f"- **job_type:** {analysis_result.get('job_type')}")
        lines.append(f"- **status:** {analysis_result.get('status')}")
        lines.append(f"- **message:** {analysis_result.get('message')}")

        lines.append("\n## 資料預覽")
        lines.append(f"- **列數:** {preview.get('rows', '?')}")
        lines.append(f"- **欄數:** {preview.get('columns', '?')}")
        if column_names:
            rendered_cols = ", ".join(column_names[:8])
            if len(column_names) > 8:
                rendered_cols += f" ... 共 {len(column_names)} 欄"
            lines.append(f"- **欄位:** {rendered_cols}")
        if sample_rows:
            lines.append(f"- **sample_rows:** {sample_rows}")
        dtypes = preview.get("dtypes")
        if dtypes:
            _append_nested_markdown(lines, "欄位型別", dtypes)
        lines.append(
            "\n這類 direct analyze 回應代表工作已送入 vendor stats-service 佇列；"
            "若要追蹤完成狀態，請用 job_id 查詢 /jobs/{job_id}。"
        )
    elif _is_async_job_contract(analysis_result):
        lines.append("\n## 工作提交摘要")
        lines.append(f"- **job_id:** {analysis_result.get('job_id')}")
        lines.append(f"- **job_type:** {analysis_result.get('job_type')}")
        lines.append(f"- **status:** {analysis_result.get('status')}")
        if "progress" in analysis_result:
            progress = analysis_result.get("progress")
            if isinstance(progress, (int, float)):
                lines.append(f"- **progress:** {float(progress):.1%}")
            else:
                lines.append(f"- **progress:** {progress}")
        status_message = analysis_result.get("status_message") or analysis_result.get("message")
        if status_message:
            lines.append(f"- **message:** {status_message}")
        if analysis_result.get("created_at"):
            lines.append(f"- **created_at:** {analysis_result.get('created_at')}")
        lines.append(
            "\n這類 async job 回應代表工作已送入 vendor 佇列；"
            "若要追蹤完成狀態，請用 job_id 查詢 /jobs/{job_id}。"
        )
    elif isinstance(analysis_result, dict):
        from rde.infrastructure.adapters.advanced_evidence import display_evidence

        analysis_result = display_evidence(analysis_result)
        if analysis_result.get("error"):
            lines.append(f"\n**error:** {analysis_result['error']}")
        if analysis_result.get("suggestion"):
            lines.append(f"- **suggestion:** {analysis_result['suggestion']}")
        for key, value in analysis_result.items():
            if key in {"error", "suggestion"}:
                continue
            if isinstance(value, float):
                lines.append(f"- **{key}:** {value:.4f}")
            elif isinstance(value, (int, str)):
                lines.append(f"- **{key}:** {value}")
            else:
                _append_nested_markdown(lines, key, value)
    else:
        lines.append(str(analysis_result))

    if artifact_path is not None:
        lines.append(f"\n**Artifact:** {artifact_path}")

    if not automl_available and source.startswith("local") and not source.startswith("local-lite"):
        lines.append(
            "\n💡 **提示:** automl-stat-mcp 未啟動或不可用；"
            "目前使用本地 fallback，引擎能力可能受限。"
            "啟動方式: `cd vendor/automl-stat-mcp && docker compose --profile ml up -d`"
        )

    return "\n".join(lines)


def _auto_log_decision(
    tool_name: str,
    parameters: dict[str, Any],
    rationale: str,
    result_summary: str,
    artifacts: list[str] | None = None,
) -> None:
    """H-009: Auto-enforce decision logging for every Phase 8 operation.

    Also checks plan adherence (H-007/S-011): if the operation is not
    in the locked analysis plan, auto-logs a deviation entry.
    """
    from rde.application.session import get_session
    from rde.application.pipeline import PipelinePhase
    from rde.interface.mcp.tools._shared.project_context import (
        compute_phase6_progress,
        mark_phase6_complete_if_ready,
        save_phase6_progress,
    )

    session = get_session()
    project = session.get_project()
    pipeline = session.get_pipeline(project.id)
    logger = session.get_logger(project.id)
    logger.log_decision(
        phase=PipelinePhase.EXECUTE_EXPLORATION.value,
        action=tool_name,
        tool_used=tool_name,
        parameters=parameters,
        rationale=rationale,
        result_summary=result_summary,
        artifacts=artifacts,
    )

    progress = compute_phase6_progress(project)
    progress, progress_path = save_phase6_progress(
        project,
        progress,
        last_action={
            "tool": tool_name,
            "parameters": parameters,
            "result_summary": result_summary,
        },
    )
    mark_phase6_complete_if_ready(project, pipeline, progress, progress_path)

    # Auto-detect plan deviation (S-011)
    if pipeline.plan_locked:
        from rde.interface.mcp.tools._shared import check_plan_adherence

        in_plan, deviation_msg = check_plan_adherence(project, tool_name, parameters)
        if not in_plan:
            logger.log_deviation(
                phase=PipelinePhase.EXECUTE_EXPLORATION.value,
                planned_action="(按分析計畫執行)",
                actual_action=f"{tool_name}({parameters})",
                reason=f"[S-011 自動偵測] {deviation_msg}",
                impact_assessment="需在審計時確認此偏離的合理性",
            )


# _suggest_viz_type and _suggest_outlier_strategy removed — logic moved to AnalyzeVariableUseCase.


def register_analysis_tools(server: Any) -> None:
    """Register statistical analysis MCP tools."""

    @server.tool()
    def suggest_cleaning(dataset_id: str) -> str:
        """根據品質評估建議資料清理策略。

        根據 assess_quality() 的結果，自動建議清理動作（如移除高缺失欄位、填補中位數、去重）。
        建議需經用戶確認後，以 apply_cleaning() 執行。

        Args:
            dataset_id: 已評估品質的資料集 ID（先執行 assess_quality）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_error,
            fmt_error,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call("suggest_cleaning", {"dataset_id": dataset_id})

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None

        if entry.quality_report is None:
            return fmt_error("請先執行 `assess_quality()` 再建議清理策略。")

        try:
            from rde.domain.models.cleaning import (
                CleaningAction,
                CleaningActionType,
                CleaningPlan,
            )

            plan = CleaningPlan(dataset_id=dataset_id)

            for issue in entry.quality_report.issues:
                if issue.category.value == "completeness" and issue.variable_name:
                    if issue.severity.value == "critical":
                        plan.add_action(
                            CleaningAction(
                                action_type=CleaningActionType.DROP_COLUMNS,
                                target_variable=issue.variable_name,
                                description=f"移除缺失值過多的欄位: {issue.variable_name}",
                                rationale=issue.description,
                            )
                        )
                    else:
                        plan.add_action(
                            CleaningAction(
                                action_type=CleaningActionType.FILL_MEDIAN,
                                target_variable=issue.variable_name,
                                description=f"以中位數填補缺失值: {issue.variable_name}",
                                rationale=issue.description,
                            )
                        )
                elif issue.category.value == "uniqueness":
                    plan.add_action(
                        CleaningAction(
                            action_type=CleaningActionType.REMOVE_DUPLICATES,
                            target_variable=None,
                            description="移除重複列",
                            rationale=issue.description,
                        )
                    )

            entry.cleaning_plan = plan

            if not plan.actions:
                return "✅ 資料品質良好，無需清理建議。"

            lines = [
                "# 🧹 清理建議\n",
                f"共 {len(plan.actions)} 項建議：\n",
            ]
            for i, a in enumerate(plan.actions):
                lines.append(
                    f"{i}. **[{a.action_type.value}]** {a.description}\n   理由: {a.rationale}\n"
                )

            cleaning_allowed, _ = ensure_legacy_analysis_allowed(project, "apply_cleaning")
            lines.append(
                "\n**下一步:** 使用 `apply_cleaning(dataset_id, approved_indices=[0,1,...])` 執行核准的清理動作。"
                if cleaning_allowed
                else "\n目前臨床計畫已固定資料與方法；以上僅是品質建議，不能在此計畫先單次補值或改動來源。需另立資料版本並修訂審閱計畫，再進行新研究。"
            )

            return "\n".join(lines)

        except Exception as e:
            log_tool_error("suggest_cleaning", e)
            return fmt_error(f"清理建議失敗: {e}")

    @server.tool()
    def apply_cleaning(dataset_id: str, approved_indices: list[int]) -> str:
        """執行用戶已確認的清理操作。

        執行由 suggest_cleaning() 建議、用戶核准的清理動作。
        支援 14 種清理動作（DROP/FILL/CLIP/ENCODE 等）。H-009 自動記錄。

        Args:
            dataset_id: 資料集 ID（已執行 suggest_cleaning）
            approved_indices: 核准的清理動作索引列表，如 [0, 1, 3]（對應 suggest_cleaning 報告中的編號）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_error,
            fmt_error,
            fmt_success,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "apply_cleaning",
            {
                "dataset_id": dataset_id,
                "approved_indices": approved_indices,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "apply_cleaning")
        if not ok:
            return fmt_error(msg)

        if entry.cleaning_plan is None:
            return fmt_error("請先執行 `suggest_cleaning()` 取得清理建議。")

        try:
            from copy import deepcopy
            from rde.infrastructure.adapters.dataframe_lineage import (
                apply_recorded_cleaning,
                synchronize_variables,
            )

            approved_plan = deepcopy(entry.cleaning_plan)
            approved_plan.approve_by_index(approved_indices)
            cleaned_df, logs = apply_recorded_cleaning(project, entry, approved_plan)

            rows_before = logs[0]["rows_before"] if logs else len(entry.dataframe)
            entry.dataset.variables = synchronize_variables(entry.dataset.variables, cleaned_df)
            entry.dataframe = cleaned_df
            entry.cleaning_plan = approved_plan
            entry.dataset.mark_cleaned()
            entry.dataset.row_count = len(cleaned_df)

            _auto_log_decision(
                "apply_cleaning",
                {"approved_indices": approved_indices},
                "執行用戶核准的清理動作",
                f"rows: {rows_before} → {len(cleaned_df)}",
            )

            actions_applied = len(
                [log_entry for log_entry in logs if log_entry["status"] == "applied"]
            )

            return fmt_success(
                f"清理完成: {actions_applied} 項動作已執行",
                f"- **清理前列數:** {rows_before:,}\n"
                f"- **清理後列數:** {len(cleaned_df):,}\n"
                f"- **已執行動作:** {actions_applied}",
            )

        except Exception as e:
            log_tool_error("apply_cleaning", e)
            return fmt_error(f"清理失敗: {e}")

    @server.tool()
    def analyze_variable(dataset_id: str, variable_name: str) -> str:
        """分析單一變數的分佈與描述統計。

        自動判斷常態性 (S-001)、建議轉換 (S-004)、偵測極端值 (S-006)、
        建議圖表類型 (S-003)。H-009 自動記錄。

        Args:
            dataset_id: 資料集 ID（由 load_dataset 或 run_intake 回傳）
            variable_name: 要分析的變數名稱，如 "age"、"sofa_score"、"treatment_group"
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            fmt_table,
            ensure_minimum_sample_size,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call("analyze_variable", {"variable_name": variable_name})

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "analyze_variable")
        if not ok:
            return fmt_error(msg)
        ok, msg = ensure_minimum_sample_size(entry)
        if not ok:
            return fmt_error(msg)

        try:
            from rde.application.use_cases.analyze_variable import AnalyzeVariableUseCase
            from rde.infrastructure.adapters import ScipyStatisticalEngine

            engine = ScipyStatisticalEngine()
            use_case = AnalyzeVariableUseCase(engine)
            profile = use_case.execute(entry.dataset, entry.dataframe, variable_name)

            lines = [f"# 📊 單變數分析 — `{profile.variable_name}`\n"]
            lines.append(f"- **觀測數:** {profile.count}")
            lines.append(f"- **缺失:** {profile.missing_count} ({profile.missing_rate:.1%})")
            lines.append(f"- **唯一值:** {profile.n_unique}")

            if profile.descriptive:
                d = profile.descriptive
                lines.append("\n## 描述統計")
                lines.append(
                    fmt_table(
                        ["統計量", "值"],
                        [
                            ["平均值", f"{d['mean']:.4f}"],
                            ["標準差", f"{d['std']:.4f}"],
                            ["最小值", f"{d['min']:.4f}"],
                            ["25%", f"{d['q1']:.4f}"],
                            ["中位數", f"{d['median']:.4f}"],
                            ["75%", f"{d['q3']:.4f}"],
                            ["最大值", f"{d['max']:.4f}"],
                            ["偏態", f"{d['skewness']:.4f}"],
                            ["峰度", f"{d['kurtosis']:.4f}"],
                        ],
                    )
                )

                if profile.normality_test:
                    nt = profile.normality_test
                    is_normal = nt.p_value > 0.05
                    icon = "✅" if is_normal else "⚠️"
                    lines.append(
                        f"\n{icon} **[S-001] 常態性:** Shapiro-Wilk p = {nt.p_value:.4f} "
                        f"({'常態' if is_normal else '非常態 — 建議無母數檢定'})"
                    )

            elif profile.top_values:
                lines.append(f"\n## 類別分佈 (前 {len(profile.top_values)})")
                lines.append(
                    fmt_table(
                        ["值", "計數"],
                        [[val, cnt] for val, cnt in profile.top_values],
                    )
                )

            if profile.advisories:
                lines.append("\n## 💡 建議")
                for a in profile.advisories:
                    lines.append(f"- {a}")

            if profile.viz_suggestion:
                lines.append(f"- [S-003] 建議圖表: {profile.viz_suggestion}")

            # H-009: Auto-log
            _auto_log_decision(
                "analyze_variable",
                {"variable_name": variable_name},
                "單變數分析",
                f"{variable_name}: {profile.variable_type}",
            )

            log_tool_result("analyze_variable", f"{variable_name}: {profile.variable_type}")
            return "\n".join(lines)

        except Exception as e:
            log_tool_error("analyze_variable", e)
            return fmt_error(f"分析失敗: {e}")

    @server.tool()
    def compare_groups(
        dataset_id: str,
        outcome_variables: list[str],
        group_variable: str,
        is_paired: bool = False,
        subject_variable: str | None = None,
        alpha: float | None = None,
        missing_strategy: str | None = None,
        multiple_comparison_method: str | None = None,
    ) -> str:
        """組間比較，自動選擇適當統計檢定。

        政策未指定時使用鎖定計畫。listwise 使用本次所有結果／組別的共同完整列，
        pairwise 使用各結果／組別的完整列；配對比較始終按 subject key 配對。
        本次所有結果檢定構成一個校正家族，保留 raw / adjusted p，不跨呼叫校正。

        自動應用: S-001 (常態性 → 有母數/無母數), S-002 (多重比較),
        S-008 (樣本平衡), S-009 (effect size), S-010 (power)。H-009 自動記錄。
        單一正式 clinical study 計畫不允許此入口，執行前拒絕；一般探索流程沿用 S-011 偏離紀錄。

        Args:
            dataset_id: 資料集 ID
            outcome_variables: 要比較的結果變數列表，如 ["sofa_score", "mortality"]
            group_variable: 分組變數，如 "treatment_group"、"gender"
            is_paired: 是否為配對資料（如前後測），預設 false
            subject_variable: 長格式配對資料必填的個案鍵；寬格式請用 run_repeated_measures
            alpha: 顯著水準；省略時讀取鎖定計畫
            missing_strategy: listwise / pairwise；省略時讀取鎖定計畫
            multiple_comparison_method: bonferroni / holm / fdr (BH)；省略時讀取鎖定計畫
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "compare_groups",
            {
                "outcome_variables": outcome_variables,
                "group_variable": group_variable,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "compare_groups")
        if not ok:
            return fmt_error(msg)

        try:
            from dataclasses import replace
            from rde.application.use_cases.compare_groups import CompareGroupsUseCase
            from rde.infrastructure.persistence.artifact_store import ArtifactStore
            from rde.infrastructure.adapters import ScipyStatisticalEngine

            engine = ScipyStatisticalEngine()
            use_case = CompareGroupsUseCase(engine)
            analysis_df, plausibility_notes, plausibility_summary = _sanitize_analysis_frame(
                entry.dataframe,
                [*outcome_variables, group_variable],
            )

            policy = _inference_policy(project, alpha, missing_strategy, multiple_comparison_method)
            result = use_case.execute(
                dataset=entry.dataset,
                raw_data=analysis_df,
                outcome_variables=outcome_variables,
                group_variable=group_variable,
                is_paired=is_paired,
                subject_variable=subject_variable,
                **policy,
            )

            if not is_paired and os.environ.get("RDE_COMPARE_AUTO_FIGURES", "0") == "1":
                figures, figure_warnings = _auto_create_group_comparison_figures(
                    project=project,
                    dataset=entry.dataset,
                    dataframe=analysis_df,
                    outcome_variables=outcome_variables,
                    group_variable=group_variable,
                )
            else:
                figures, figure_warnings = [], []
            result = replace(result, figures=tuple(figure["path"] for figure in figures))
            entry.analysis_results.append(result)

            lines = [f"# 📊 組間比較 — by `{group_variable}`\n"]

            # S-008: Sample balance check
            df = analysis_df
            group_counts = df[group_variable].value_counts()
            min_n = group_counts.min()
            max_n = group_counts.max()
            if max_n > 0 and min_n / max_n < 0.5:
                lines.append(
                    f"⚠️ **[S-008] 組間不平衡:** "
                    f"最小組 n={min_n}, 最大組 n={max_n}。"
                    f"考慮使用加權分析或 bootstrap。\n"
                )

            for t in result.tests:
                sig_icon = "🟢" if t.is_significant else "⚪"
                lines.append(f"## {sig_icon} {', '.join(t.variables_involved)}")
                lines.append(f"- **檢定:** {t.test_name}")
                statistic_text = (
                    f"{t.statistic:.4f}" if t.statistic is not None else "+∞（樣本勝算比分母為零）"
                )
                lines.append(f"- **統計量:** {statistic_text}")
                lines.append(f"- **原始 p 值:** {t.p_value:.6g}")
                lines.append(
                    f"- **校正 p 值 ({t.correction_method}):** {t.adjusted_p_value:.6g}；α={t.alpha:g}"
                )
                lines.append(f"- **各組實際納入數:** {list(t.sample_sizes)}")
                lines.append(f"- **組別順序:** {list(t.group_labels)}")
                if t.effect_direction:
                    lines.append(f"- **效果量方向:** {t.effect_direction}")
                details = result.tables.get("test_details", {}).get(t.variables_involved[0], {})
                if details.get("p_value_method"):
                    engine_note = (
                        f" ({details['engine']} {details['engine_version']})"
                        if details.get("engine") and details.get("engine_version")
                        else ""
                    )
                    lines.append(f"- **p 值方法:** {details['p_value_method']}{engine_note}")

                # S-009: Effect size
                if t.effect_size is not None:
                    lines.append(f"- **效果量 ({t.effect_size_name}):** {t.effect_size:.3f}")
                elif t.effect_size_status == "positive_infinity":
                    lines.append(
                        "- **樣本勝算比 (OR):** +∞；零儲存格造成無有限估計值，不能解讀成母體效果無限大。未估計信賴區間。"
                    )
                else:
                    lines.append("- ⚠️ [S-009] 未計算效果量")

                lines.append(f"- **解讀:** {t.interpretation}")
                case_set = result.tables.get("case_sets", {}).get(t.variables_involved[0])
                if case_set and is_paired:
                    lines.append(
                        f"- **Complete subject pairs:** {case_set['n_complete_pairs']} / {case_set['n_subjects']}; excluded subjects: {case_set['n_excluded_subjects']}; unidentified rows: {case_set['n_unidentified_rows']}; order: {case_set['group_order']}"
                    )

                elif case_set:
                    lines.append(
                        f"- **Case set ({case_set['strategy']}):** {case_set['n_analyzed']} / {case_set['n_input']}; excluded: {case_set['n_excluded']}"
                    )

                lines.append("")

            family = result.tables["multiplicity"]
            lines.append(
                f"**多重檢定家族:** {family['size']} 個結果檢定，{family['method']}；範圍僅本次呼叫，不包含模型係數、其他呼叫或探索分支。"
            )

            if result.warnings:
                lines.append("\n**警告:**")
                for w in result.warnings:
                    lines.append(f"- {w}")

            if figure_warnings:
                lines.append("\n**Figure fallback warnings:**")
                for warning in figure_warnings:
                    lines.append(f"- {warning}")

            if figures:
                lines.append("\n## Figures")
                for figure in figures:
                    lines.append(
                        f"- `{figure['path']}` ({figure['plot_type']}: {figure['variable']} by {figure['group_variable']})"
                    )

            if plausibility_notes:
                lines.append("\n## 資料合理性防護")
                for note in plausibility_notes:
                    lines.append(f"- {note}")

            store = ArtifactStore(project.artifacts_dir)
            phase_dir = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
            artifact_stem = (
                f"compare_groups_{_safe_filename_token(group_variable)}_"
                f"{_safe_filename_token('_'.join(outcome_variables))}"
            )
            json_filename = _unique_phase_artifact_filename(phase_dir, f"{artifact_stem}.json")
            md_filename = _unique_phase_artifact_filename(phase_dir, f"{artifact_stem}.md")
            tests_payload = [
                {
                    "test_name": t.test_name,
                    "variables": list(t.variables_involved),
                    "statistic": t.statistic,
                    "statistic_status": t.statistic_status,
                    "p_value": t.p_value,
                    "adjusted_p_value": t.adjusted_p_value,
                    "alpha": t.alpha,
                    "significant": t.is_significant,
                    "correction_method": t.correction_method,
                    "sample_sizes": list(t.sample_sizes),
                    "effect_size": t.effect_size,
                    "effect_size_name": t.effect_size_name,
                    "effect_size_status": t.effect_size_status,
                    "effect_direction": t.effect_direction,
                    "group_labels": list(t.group_labels),
                    "interpretation": t.interpretation,
                }
                for t in result.tests
            ]
            json_path = store.save(
                PipelinePhase.EXECUTE_EXPLORATION,
                json_filename,
                {
                    "method_contract": "comparison-inference-v2",
                    "dataset_id": dataset_id,
                    "group_variable": group_variable,
                    "outcome_variables": outcome_variables,
                    "is_paired": is_paired,
                    "subject_variable": subject_variable,
                    "case_sets": result.tables.get("case_sets", {}),
                    "test_details": result.tables.get("test_details", {}),
                    "policy": policy,
                    "multiplicity": family,
                    "summary": result.summary,
                    "tests": tests_payload,
                    "figures": figures,
                    "warnings": list(result.warnings) + figure_warnings,
                },
            )
            md_path = store.save(
                PipelinePhase.EXECUTE_EXPLORATION,
                md_filename,
                "\n".join(lines),
            )

            from ._shared.generic_evidence import seal_output

            seal_output(project, [json_path, md_path], identity={"comparison": json_filename})

            # H-009
            _auto_log_decision(
                "compare_groups",
                {
                    "outcome_variables": outcome_variables,
                    "group_variable": group_variable,
                    "is_paired": is_paired,
                    "subject_variable": subject_variable,
                    **policy,
                },
                "組間比較分析",
                (
                    f"{len(result.tests)} tests, {len(result.significant_tests)} significant"
                    + (f"; {plausibility_summary}" if plausibility_summary else "")
                ),
                artifacts=[
                    json_path.name,
                    md_path.name,
                    *[figure["path"] for figure in figures],
                ],
            )

            log_tool_result("compare_groups", f"{len(result.tests)} tests")
            return "\n".join(lines)

        except ValueError as e:
            return fmt_error(str(e))
        except Exception as e:
            log_tool_error("compare_groups", e)
            return fmt_error(f"組間比較失敗: {e}")

    @server.tool()
    def correlation_matrix(
        dataset_id: str,
        variables: list[str] | None = None,
        missing_strategy: str | None = None,
    ) -> str:
        """計算相關性矩陣，自動檢查共線性 (S-007)。H-009 自動記錄。

        回報高相關變數對；這不是 VIF 計算。列出每一對實際 n，僅描述相關，不進行 p 值檢定。

        Args:
            dataset_id: 資料集 ID
            variables: 要分析的數值變數列表，如 ["age", "bmi", "creatinine"]（可選，空則分析所有數值變數）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_error,
            fmt_error,
            fmt_table,
            ensure_minimum_sample_size,
            ensure_phase_ready,
        )
        import pandas as pd
        from rde.application.pipeline import PipelinePhase

        log_tool_call("correlation_matrix", {"variables": variables})

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "correlation_matrix")
        if not ok:
            return fmt_error(msg)
        ok, msg = ensure_minimum_sample_size(entry)
        if not ok:
            return fmt_error(msg)

        try:
            from rde.domain.services.collinearity_checker import check_collinearity
            from rde.domain.models.variable import VariableRole, VariableType

            df = entry.dataframe
            measurement_types = {VariableType.CONTINUOUS, VariableType.BIOMARKER}
            non_measurement_roles = {VariableRole.GROUP, VariableRole.ID}
            variable_types = _variable_type_lookup(entry.dataset)
            variable_roles = {variable.name: variable.role for variable in entry.dataset.variables}
            if variables:
                numeric_cols = [
                    v
                    for v in variables
                    if v in df.columns
                    and pd.api.types.is_numeric_dtype(df[v])
                    and variable_types.get(v) in measurement_types
                    and variable_roles.get(v) not in non_measurement_roles
                ]
            else:
                numeric_cols = [
                    v.name
                    for v in entry.dataset.variables
                    if v.name in df.columns
                    and pd.api.types.is_numeric_dtype(df[v.name])
                    and v.variable_type in measurement_types
                    and v.role not in non_measurement_roles
                ]

            if len(numeric_cols) < 2:
                return fmt_error("需要至少 2 個連續/biomarker 數值變數進行相關性分析。")

            analysis_df, plausibility_notes, plausibility_summary = _sanitize_analysis_frame(
                df,
                numeric_cols,
            )

            from rde.domain.services.analysis_policy import correlation_with_cases
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            policy = _inference_policy(project, missing_strategy=missing_strategy)
            result = correlation_with_cases(analysis_df, numeric_cols, policy["missing_strategy"])
            corr = result.pop("matrix")
            result["matrix"] = corr.astype(object).where(corr.notna(), None).to_dict()
            artifact = ArtifactStore(project.artifacts_dir).save(
                PipelinePhase.EXECUTE_EXPLORATION, "correlation_matrix.json", result
            )

            lines = ["# 📊 相關性矩陣\n"]

            # Build table via fmt_table
            header = [""] + numeric_cols
            rows = []
            for row_name in numeric_cols:
                rows.append([row_name] + [f"{corr.loc[row_name, c]:.3f}" for c in numeric_cols])
            lines.append(fmt_table(header, rows))

            lines.append(
                f"\n**Missing strategy:** {policy['missing_strategy']}; descriptive Pearson correlations, no p-value tests."
            )
            lines.append(
                fmt_table(
                    ["Pair", "Analyzed", "Excluded"],
                    [
                        [pair, case["n_analyzed"], case["n_excluded"]]
                        for pair, case in result["case_sets"].items()
                    ],
                )
            )
            lines.append(f"\n**Artifact:** {artifact}")

            # S-007: Collinearity check (delegated to domain service)
            check_frame = (
                analysis_df.dropna(subset=numeric_cols)
                if policy["missing_strategy"] == "listwise"
                else analysis_df
            )
            report = check_collinearity(check_frame, numeric_cols)
            if report.has_collinearity:
                lines.append("\n## ⚠️ [S-007] 高共線性")
                for w in report.format_warnings():
                    lines.append(f"- {w}")
                lines.append("\n建議: 考慮移除一個變數或使用 VIF 進一步評估。")

            if plausibility_notes:
                lines.append("\n## 資料合理性防護")
                for note in plausibility_notes:
                    lines.append(f"- {note}")

            # H-009
            _auto_log_decision(
                "correlation_matrix",
                {"variables": numeric_cols, "missing_strategy": policy["missing_strategy"]},
                "相關性矩陣分析",
                (
                    f"{len(numeric_cols)} vars, {len(report.pairs)} collinear pairs"
                    + (f"; {plausibility_summary}" if plausibility_summary else "")
                ),
            )

            return "\n".join(lines)

        except Exception as e:
            log_tool_error("correlation_matrix", e)
            return fmt_error(f"相關性分析失敗: {e}")

    @server.tool()
    def generate_table_one(
        dataset_id: str,
        group_variable: str,
        variables: list[str] | None = None,
        include_p_values: bool = False,
    ) -> str:
        """生成 Table 1（基線特徵表）。H-009 自動記錄。

        使用 tableone 套件生成標準化的基線特徵表，
        自動判斷類別/連續變數並選擇適當的檢定方法。

        Args:
            dataset_id: 資料集 ID
            group_variable: 分組變數，如 "treatment_group"、"disease_severity"
            variables: 要納入 Table 1 的變數列表（可選，空則納入分組變數以外的所有變數）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_minimum_sample_size,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "generate_table_one",
            {
                "group_variable": group_variable,
                "variables": variables,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "generate_table_one")
        if not ok:
            return fmt_error(msg)
        ok, msg = ensure_minimum_sample_size(entry)
        if not ok:
            return fmt_error(msg)

        df = entry.dataframe
        if group_variable not in df.columns:
            return fmt_error(f"分組變數 '{group_variable}' 不存在。")

        try:
            from rde.infrastructure.adapters import ScipyStatisticalEngine
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            if variables:
                cols = [v for v in variables if v in df.columns]
            else:
                cols = [c for c in df.columns if c != group_variable]

            analysis_df, plausibility_notes, plausibility_summary = _sanitize_analysis_frame(
                df,
                [*cols, group_variable],
            )

            engine = ScipyStatisticalEngine()
            result = engine.generate_table_one(
                analysis_df, group_variable, cols, include_p_values=include_p_values
            )
            case_summary = {
                "n_input": len(df),
                "n_missing_group": int(analysis_df[group_variable].isna().sum()),
                "observed_by_variable": {c: int(analysis_df[c].notna().sum()) for c in cols},
                "strategy": "available observations per baseline variable; no imputation",
                "include_p_values": include_p_values,
            }

            if "error" in result:
                return fmt_error(result["error"])

            lines = [
                f"# 📊 Table 1 — 基線特徵 by `{group_variable}`\n",
            ]

            # Use pre-rendered text table from tableone
            table_text = result.get("table_text")
            if table_text:
                lines.append(f"```\n{table_text}\n```")
            else:
                # Fallback: render from table_dict
                table_data = result.get("table_dict", {})
                if table_data:
                    # Extract column headers from first row
                    first_key = next(iter(table_data))
                    col_headers = list(table_data[first_key].keys())
                    header = [""] + col_headers
                    lines.append("| " + " | ".join(str(h) for h in header) + " |")
                    lines.append("| " + " | ".join("---" for _ in header) + " |")
                    for row_name, row_vals in table_data.items():
                        vals = [str(row_vals.get(c, "")) for c in col_headers]
                        lines.append(f"| {row_name} | " + " | ".join(vals) + " |")
                else:
                    lines.append("*Table 1 資料為空。*")

            lines.append(
                f"\n- **分組變數:** {group_variable}"
                f"\n- **變數數:** {result.get('n_variables', len(cols))}"
                f"\n- **類別變數:** {result.get('n_categorical', 0)}"
            )

            if plausibility_notes:
                lines.append("\n## 資料合理性防護")
                for note in plausibility_notes:
                    lines.append(f"- {note}")

            lines.append(
                f"\nBaseline case policy: available observations per variable; missing group = {case_summary['n_missing_group']}. P-value tests: {include_p_values} (when enabled, unadjusted)."
            )
            lines.append(str(case_summary["observed_by_variable"]))
            table_one_content = "\n".join(lines)
            store = ArtifactStore(project.artifacts_dir)
            table_one_md_path = store.save(
                PipelinePhase.EXECUTE_EXPLORATION,
                "table_one.md",
                table_one_content,
            )
            store.save(
                PipelinePhase.EXECUTE_EXPLORATION,
                "table_one.json",
                {
                    "case_summary": case_summary,
                    "group_variable": group_variable,
                    "variables": cols,
                    "table_text": result.get("table_text", ""),
                    "table_dict": result.get("table_dict", {}),
                    "n_variables": result.get("n_variables", len(cols)),
                    "n_categorical": result.get("n_categorical", 0),
                },
            )

            lines.append(f"\n**Artifact:** {table_one_md_path}")

            # H-009
            _auto_log_decision(
                "generate_table_one",
                {
                    "group_variable": group_variable,
                    "variables": cols,
                    "include_p_values": include_p_values,
                },
                "生成 Table 1 (基線特徵表)",
                (
                    f"Table 1: {result.get('n_variables', len(cols))} variables"
                    + (f"; {plausibility_summary}" if plausibility_summary else "")
                ),
                artifacts=[str(table_one_md_path)],
            )

            log_tool_result("generate_table_one", f"{len(cols)} variables")
            return "\n".join(lines)

        except Exception as e:
            log_tool_error("generate_table_one", e)
            return fmt_error(f"Table 1 生成失敗: {e}")

    @server.tool()
    def run_advanced_analysis(
        dataset_id: str,
        analysis_type: str,
        target_variable: str | None = None,
        group_variable: str | None = None,
        covariates: list[str] | None = None,
        time_variable: str | None = None,
        score_variable: str | None = None,
        problem_type: str | None = None,
        endpoint: str | None = None,
        test_type: str | None = None,
        vendor_options: dict[str, Any] | None = None,
        subject_variable: str | None = None,
        confidence_level: float | None = None,
        missing_strategy: str | None = None,
        clinical_options: dict[str, Any] | None = None,
        engine_deviation_reason: str | None = None,
    ) -> str:
        """執行進階統計分析，使用計畫鎖定的引擎。

        支援: propensity_score, survival_analysis, roc_auc,
        logistic_regression, multiple_regression。
        前瞻樣本數規劃另用 draft_sample_size_plan → 審閱核准 → run_sample_size_plan，不從當次觀察效應計算事後 power。
        臨床 local methods: risk_estimates, diagnostic_accuracy, mcnemar,
        bland_altman, cohens_kappa, gee, mixed_effects（不需 Docker）。
        計畫鎖定 automl-stat-mcp 但無法執行時會停止，不會自動換引擎。
        只有未記錄引擎的舊計畫，才會在 automl 不可用時改用本地引擎並留下紀錄。
        H-009 自動記錄 + S-011 偏離自動偵測。

        Args:
            dataset_id: 資料集 ID
            analysis_type: 分析類型，如 "propensity_score"、"survival_analysis"、"roc_auc"、"logistic_regression"
            target_variable: 目標變數（如 outcome），如 "mortality"、"readmission"（可選）
            group_variable: 分組變數，如 "treatment"（可選）
            covariates: 共變量列表，如 ["age", "sex", "bmi"]（可選）
            time_variable: survival / learning-curve 類型使用的時間或次序欄位（可選）
            score_variable: ROC 類型使用的風險分數欄位（可選）
            problem_type: AutoML 類型可顯式指定 binary / multiclass / regression（可選）
            endpoint: vendor 子端點，如 propensity full / survival cox / roc compare（可選）
            test_type: power analysis 的 test 類型，如 ttest / anova / chisquare / survival（可選）
            vendor_options: 原樣傳遞給 vendor adapter 的額外參數（可選）
            subject_variable: GEE / mixed_effects 的受試者 ID 欄位（long format）
            confidence_level: 臨床分析信賴水準（預設 0.95）
            clinical_options: threshold、positive_direction 或 family；二元輸入須明確編碼為 0/1
            engine_deviation_reason: 計畫鎖定 automl-stat-mcp 時，改用本地引擎的理由；會寫入 deviation_log（可選）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_error,
            fmt_error,
            ensure_minimum_sample_size,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "run_advanced_analysis",
            {
                "analysis_type": analysis_type,
                "target_variable": target_variable,
                "group_variable": group_variable,
                "time_variable": time_variable,
                "score_variable": score_variable,
                "problem_type": problem_type,
                "endpoint": endpoint,
                "test_type": test_type,
                "vendor_options": vendor_options,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "run_advanced_analysis")
        if not ok:
            return fmt_error(msg)
        ok, msg = ensure_minimum_sample_size(entry)
        if not ok:
            return fmt_error(msg)

        try:
            from rde.infrastructure.adapters import get_analysis_delegator
            from rde.infrastructure.adapters.analysis_delegator import (
                AUTOML_PREFERRED,
                describe_failure,
                describe_fallback,
            )
            from ._shared.engine_policy import locked_engine

            engine = locked_engine(project)
            if engine_deviation_reason is not None and (
                engine != "automl-stat-mcp"
                or _normalize_analysis_type(analysis_type) not in AUTOML_PREFERRED
                or not engine_deviation_reason.strip()
            ):
                return fmt_error(
                    "engine_deviation_reason 只適用於計畫鎖定 automl-stat-mcp 的分析，且必須說明理由。",
                    code="ENGINE_DEVIATION_NOT_APPLICABLE",
                )

            delegator = get_analysis_delegator()
            policy = _inference_policy(project, missing_strategy=missing_strategy)
            confidence_level = 1 - policy["alpha"] if confidence_level is None else confidence_level
            if not 0 < confidence_level < 1:
                raise ValueError("confidence_level must be strictly between 0 and 1.")
            from ._shared.generic_evidence import ensure_model_call

            ensure_model_call(
                project,
                analysis_type=analysis_type,
                target_variable=target_variable,
                covariates=covariates,
                confidence_level=confidence_level,
                overrides={
                    "vendor_options": vendor_options,
                    "clinical_options": clinical_options,
                    "subject_variable": subject_variable,
                    "group_variable": group_variable,
                    "time_variable": time_variable,
                    "score_variable": score_variable,
                    "endpoint": endpoint,
                    "test_type": test_type,
                    "problem_type": problem_type,
                },
            )

            config: dict = {
                "variables": [],
                "project_name": f"rde_{dataset_id}",
                "user_id": f"rde-{project.id}",
            }
            if target_variable:
                config["variables"].append(target_variable)
                config["target"] = target_variable
            if group_variable:
                config["group_var"] = group_variable
                if group_variable not in config["variables"]:
                    config["variables"].append(group_variable)
            if covariates:
                config["covariates"] = covariates
                config["variables"].extend(covariates)
            if time_variable:
                config["time_variable"] = time_variable
                config["variables"].append(time_variable)
                if _normalize_analysis_type(analysis_type) == "learning_curve_cusum":
                    config["trial_var"] = time_variable
            if score_variable:
                config["score_variable"] = score_variable
                config["variables"].append(score_variable)
            if problem_type:
                config["problem_type"] = problem_type
            if endpoint:
                config["endpoint"] = endpoint
            if test_type:
                config["test_type"] = test_type
            clean_vendor_options = (
                {key: value for key, value in vendor_options.items() if value is not None}
                if vendor_options
                else {}
            )
            if clean_vendor_options:
                config.update(clean_vendor_options)

            if clinical_options:
                unknown = set(clinical_options) - {"threshold", "positive_direction", "family"}
                if unknown:
                    return fmt_error(f"Unknown clinical_options: {sorted(unknown)}")
                config.update(clinical_options)
            config["confidence_level"] = confidence_level
            config["missing_strategy"] = policy["missing_strategy"]
            if subject_variable:
                config["subject_variable"] = subject_variable
                config["variables"].append(subject_variable)

            config["variables"] = list(dict.fromkeys(config["variables"]))
            decision_config = dict(config)
            if clean_vendor_options:
                decision_config["vendor_options"] = dict(clean_vendor_options)

            analysis_df, plausibility_notes, plausibility_summary = _sanitize_analysis_frame(
                entry.dataframe,
                config["variables"],
            )

            from rde.infrastructure.visualization.advanced_publication import METHODS
            from rde.infrastructure.adapters.dataframe_lineage import bind_source

            source_binding = bind_source(project, entry) if analysis_type in METHODS else None

            if engine_deviation_reason is not None:
                from rde.application.session import get_session

                # Recorded first, so the changed engine cannot run without it.
                get_session().get_logger(project.id).log_deviation(
                    phase=PipelinePhase.EXECUTE_EXPLORATION.value,
                    planned_action=f"{analysis_type} on {engine}",
                    actual_action=f"{analysis_type} on the local engine",
                    reason=engine_deviation_reason.strip(),
                    impact_assessment=(
                        "Not assessed. Methods and estimates can differ between engines."
                    ),
                )
                result = delegator.run_analysis(analysis_df, analysis_type, config, engine="local")
                result["delegation"] = {
                    "preferred_engine": engine,
                    "locked": True,
                    "status": "deviated",
                }
            else:
                result = delegator.run_analysis(analysis_df, analysis_type, config, engine=engine)

            source = result["source"]
            analysis_result = result["result"]
            delegation = result.get("delegation")
            fallback_note = describe_fallback(delegation)
            if isinstance(analysis_result, dict):
                analysis_result["inference_policy"] = {
                    **policy,
                    "plan_alpha": policy["alpha"],
                    "alpha": 1 - confidence_level,
                    "confidence_level": confidence_level,
                    "interval_scope": "pointwise, not multiplicity adjusted",
                    "multiplicity_scope": "model coefficients and estimates unadjusted; not included in compare_groups family",
                    "case_policy": "model/estimator-specific complete observations; pairwise applies only to comparisons/correlations",
                }

            artifact_path = _save_advanced_analysis_artifact(
                project,
                dataset_id=dataset_id,
                analysis_type=analysis_type,
                source=source,
                config=decision_config,
                analysis_result=analysis_result,
                delegation=delegation,
            )
            if isinstance(analysis_result, dict) and analysis_result.get("error"):
                from rde.application.session import get_session

                get_session().get_logger(project.id).log_decision(
                    phase=PipelinePhase.EXECUTE_EXPLORATION.value,
                    action="run_advanced_analysis_failed",
                    tool_used="run_advanced_analysis",
                    parameters={
                        **decision_config,
                        "analysis_type": analysis_type,
                        "execution_status": "failed",
                        **({"delegation": delegation} if delegation else {}),
                    },
                    rationale="Preserve failed analysis evidence without counting it as completed coverage.",
                    result_summary=str(analysis_result["error"]),
                    artifacts=[artifact_path.name],
                )
                failure = describe_failure(delegation)
                return fmt_error(
                    str(analysis_result["error"]),
                    detail=f"Failure artifact: {artifact_path.name}"
                    + (f"\n{failure}" if failure else ""),
                    suggestion=str(analysis_result.get("suggestion", "")),
                )
            from rde.infrastructure.clinical.advanced_report import supported as readable_advanced

            study_path = None
            if (
                source_binding
                and source_binding["status"] == "verified"
                and readable_advanced(analysis_result)
            ):
                from rde.interface.mcp.tools._shared.advanced_study import save_advanced_study

                study_path, study, study_report = save_advanced_study(
                    project,
                    entry,
                    raw_artifact=artifact_path,
                    analysis_type=analysis_type,
                    source=source,
                    config=decision_config,
                    analysis_result=analysis_result,
                    source_binding=source_binding,
                    analysis_frame=analysis_df,
                    plausibility_notes=plausibility_notes,
                    plausibility_summary=plausibility_summary,
                )
                figures, figure_warnings = study["figures"], []
            else:
                figures, figure_warnings = _auto_create_advanced_analysis_figures(
                    project=project,
                    dataset=entry.dataset,
                    dataframe=analysis_df,
                    analysis_type=analysis_type,
                    source=source,
                    analysis_result=analysis_result,
                    config=decision_config,
                )

            rendered_output = _format_advanced_analysis_output(
                analysis_type=analysis_type,
                source=source,
                analysis_result=analysis_result,
                artifact_path=artifact_path,
                automl_available=(
                    False if source.startswith("local-clinical") else delegator.automl_available
                ),
                source_binding=source_binding,
            )
            if isinstance(analysis_result, dict):
                from rde.infrastructure.clinical.advanced_report import (
                    supported as readable_advanced,
                )

                if not readable_advanced(analysis_result):
                    rendered_output += "\n\n## Inference policy\n" + str(
                        analysis_result["inference_policy"]
                    )
                if analysis_result.get("case_set") and not readable_advanced(analysis_result):
                    cases = analysis_result["case_set"]
                    rendered_output += f"\n\n**Case set:** {cases.get('n_analyzed')} / {cases.get('n_input')}; excluded: {cases.get('n_excluded')}. {cases.get('strategy')}"
            if study_path:
                rendered_output = (
                    study_report
                    + f"\n\n原始數值紀錄：`{artifact_path.name}`；投稿圖來源：`{study_path.name}`。"
                )
            elif figures:
                rendered_output += "\n\n## Figures\n" + "\n".join(
                    f"- `{figure['path']}` ({figure['plot_type']})" for figure in figures
                )
            if figure_warnings:
                rendered_output += "\n\n## Figure fallback warnings\n" + "\n".join(
                    f"- {warning}" for warning in figure_warnings
                )
            if plausibility_notes:
                rendered_output += "\n\n## 資料合理性防護\n" + "\n".join(
                    f"- {note}" for note in plausibility_notes
                )
            if fallback_note:
                rendered_output += "\n\n" + fallback_note
            markdown_artifact_path = _save_advanced_analysis_markdown_artifact(
                project,
                analysis_type=analysis_type,
                analysis_result=analysis_result,
                content=rendered_output,
            )

            decision_summary = _summarize_advanced_analysis_result(analysis_result)

            # H-009
            decision_parameters = _build_advanced_analysis_decision_parameters(
                analysis_type=analysis_type,
                source=source,
                target_variable=target_variable,
                group_variable=group_variable,
                covariates=covariates,
                time_variable=time_variable,
                score_variable=score_variable,
                problem_type=problem_type,
                endpoint=endpoint,
                test_type=test_type,
                config=decision_config,
            )
            if delegation:
                decision_parameters["delegation"] = delegation
            _auto_log_decision(
                "run_advanced_analysis",
                decision_parameters,
                f"進階分析: {analysis_type}",
                (
                    f"source={source}; {decision_summary}"
                    + (f"; {plausibility_summary}" if plausibility_summary else "")
                ),
                artifacts=[
                    artifact_path.name,
                    markdown_artifact_path.name,
                    *([study_path.name] if study_path else []),
                    *[figure["path"] for figure in figures],
                ],
            )

            return rendered_output

        except Exception as e:
            log_tool_error("run_advanced_analysis", e)
            return fmt_error(f"進階分析失敗: {e}")

    @server.tool()
    def run_repeated_measures(
        dataset_id: str,
        variables: str,
        alpha: float = 0.05,
        posthoc_case_strategy: str = "complete",
        subject_variable: str | None = None,
    ) -> str:
        """執行兩時點 Wilcoxon 或 3+ 時點 Friedman 重複量測分析。

        兩時點使用依原始列對齊的 Wilcoxon signed-rank；3+ 時點使用共同完整
        個案的 Friedman，顯著時執行 Bonferroni post-hoc。每個結果都回報
        個別時點可觀察數、完整配對數與排除數，避免把 pairwise 誤寫成固定 cohort。
        H-009 自動記錄 + S-011 偏離自動偵測。

        Args:
            dataset_id: 已載入的資料集 ID
            variables: 逗號分隔的重複測量欄位名稱（至少 2 個）
            alpha: 顯著水準（預設 0.05），用於判定顯著性和 Bonferroni 校正
            subject_variable: 寬格式的一列一人識別欄；指定時逐列驗證非空且唯一
            posthoc_case_strategy: 3+ 時點 post-hoc 使用 complete（共同完整 cohort）
                或 pairwise（每一對各自完整配對）；Friedman 主檢定永遠使用共同完整 cohort
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_error,
            fmt_error,
            fmt_table,
            ensure_minimum_sample_size,
            ensure_phase_ready,
        )
        from rde.application.pipeline import PipelinePhase

        log_tool_call(
            "run_repeated_measures",
            {
                "dataset_id": dataset_id,
                "variables": variables,
                "alpha": alpha,
                "posthoc_case_strategy": posthoc_case_strategy,
                "subject_variable": subject_variable,
            },
        )

        ok, msg, project, entry = ensure_phase_ready(
            PipelinePhase.EXECUTE_EXPLORATION,
            dataset_id=dataset_id,
            require_dataset=True,
        )
        if not ok:
            return fmt_error(msg)
        assert project is not None
        assert entry is not None
        ok, msg = ensure_legacy_analysis_allowed(project, "run_repeated_measures")
        if not ok:
            return fmt_error(msg)
        ok, msg = ensure_minimum_sample_size(entry)
        if not ok:
            return fmt_error(msg)

        var_list = [v.strip() for v in variables.split(",") if v.strip()]
        if not 0 < alpha < 1:
            return fmt_error("alpha 必須介於 0 與 1。")
        if len(var_list) < 2:
            return fmt_error("至少需要 2 個重複測量變數（如 24h, 48h）。")
        posthoc_case_strategy = posthoc_case_strategy.strip().lower()
        if posthoc_case_strategy not in {"complete", "pairwise"}:
            return fmt_error("posthoc_case_strategy 必須是 complete 或 pairwise。")

        # Validate columns exist
        missing_cols = [v for v in var_list if v not in entry.dataframe.columns]
        if missing_cols:
            return fmt_error(f"找不到欄位: {', '.join(missing_cols)}")

        try:
            from rde.infrastructure.adapters import ScipyStatisticalEngine

            from rde.infrastructure.persistence.artifact_store import ArtifactStore
            from rde.interface.mcp.tools._shared.repeated_readiness import repeated_plan, digest
            import time

            locked = repeated_plan(ArtifactStore(project.artifacts_dir))
            if locked and locked["test"] != {
                "variables": variables,
                "alpha": alpha,
                "posthoc_case_strategy": posthoc_case_strategy,
                "subject_variable": subject_variable,
            }:
                return fmt_error("Repeated execution arguments differ from the locked plan.")
            engine = ScipyStatisticalEngine()
            from rde.domain.services.repeated_measures import prepare_repeated_frame
            import scipy

            analysis_df, case_ledger, plausibility_notes = prepare_repeated_frame(
                entry.dataframe, var_list, subject_variable
            )
            plausibility_summary = "; ".join(plausibility_notes) or None
            test_name = "Wilcoxon signed-rank test" if len(var_list) == 2 else "Friedman test"
            result = engine.run_test(
                analysis_df,
                test_name,
                var_list,
                alpha=alpha,
                posthoc_case_strategy=posthoc_case_strategy,
            )
            if result.get("error"):
                return fmt_error(str(result["error"]))

            result["case_ledger"] = case_ledger
            result["engine"] = {"name": "scipy", "version": scipy.__version__}
            result["wilcoxon_policy"] = {
                "alternative": "two-sided",
                "zero_method": "wilcox",
                "correction": False,
                "method": "auto",
                "rounding": "none",
                "all_zero_convention": "W=0, p=1, r=0",
                "effect_direction": "later listed timepoint minus earlier listed timepoint",
            }
            analysis_label = "Wilcoxon signed-rank" if len(var_list) == 2 else "Friedman"
            lines = [f"# 📊 重複測量分析 — {analysis_label}\n"]
            lines.append(f"**變數（按核准順序）:** {', '.join(var_list)}")
            lines.append(
                f"**受試者欄位:** {subject_variable or '未指定，依原始列對齊'}；SciPy {scipy.__version__}。"
            )
            lines.append(
                "配對差值與 r 方向均為後列時點減前列時點。Wilcoxon：two-sided、wilcox、correction=false、method=auto、不自動四捨五入；全部差值為零時採 W=0、p=1、r=0 的明示慣例。"
            )
            lines.append(
                "Wilcoxon 的差值分布須具對稱性，各受試者間須獨立；時間差異不等於組間治療效果，也未估計時間×治療交互作用。"
            )
            for warning in result.get("warnings", []):
                lines.append(f"**方法限制:** {warning}")

            case_handling = result.get("case_handling", {})
            observed_counts = case_handling.get("observed_by_variable", {})
            lines.append("\n## Case-set ledger")
            case_rows = [[variable, observed_counts.get(variable, "?")] for variable in var_list]
            if len(var_list) == 2:
                complete_n = case_handling.get("complete_pairs", result.get("n_pairs", "?"))
                excluded_n = case_handling.get("excluded_unpaired_rows", "?")
                case_rows.extend(
                    [
                        ["同列完整配對", complete_n],
                        ["因任一時點缺失而排除", excluded_n],
                    ]
                )
                lines.append(
                    "本比較只保留同一原始列同時具有兩個時點的個案；不會各欄分別刪除缺失後重新配對。"
                )
            else:
                complete_n = case_handling.get("complete_cases", result.get("n_complete", "?"))
                excluded_n = case_handling.get("excluded_incomplete_rows", "?")
                case_rows.extend(
                    [
                        ["Friedman 共同完整個案", complete_n],
                        ["因任一時點缺失而排除", excluded_n],
                    ]
                )
                lines.append(
                    "Friedman 主檢定使用所有時點共同完整的固定 cohort；"
                    f"post-hoc case strategy = {posthoc_case_strategy}."
                )
            lines.append(fmt_table(["Case-set 項目", "n"], case_rows))

            p = float(result.get("p_value", 1.0))
            effect = float(result.get("effect_size", 0.0))
            stat = float(result.get("statistic", 0.0))
            sig = "✅ 顯著" if p < alpha else "— 不顯著"
            lines.append("\n## 主檢定")
            if len(var_list) == 2:
                lines.append(
                    fmt_table(
                        ["統計量", "值"],
                        [
                            ["Wilcoxon W", f"{stat:.3f}"],
                            ["p-value", f"{p:.6g}"],
                            ["Matched-pairs rank-biserial r", f"{effect:.3f}"],
                            ["判定", sig],
                        ],
                    )
                )
                change = result.get("change_summary", {})
                if change:
                    lines.append(
                        "\n**配對變化:** "
                        f"{change.get('direction')}; mean={float(change.get('mean', 0.0)):.3f}, "
                        f"median={float(change.get('median', 0.0)):.3f}, "
                        f"SD={float(change.get('std', 0.0)):.3f}."
                    )
            else:
                lines.append(
                    fmt_table(
                        ["統計量", "值"],
                        [
                            ["Friedman χ²", f"{stat:.3f}"],
                            ["p-value", f"{p:.6g}"],
                            ["Kendall's W", f"{effect:.3f}"],
                            ["判定", sig],
                        ],
                    )
                )

            if result.get("descriptives"):
                lines.append("\n## 各時間點描述統計（主檢定共同完整個案）")
                desc_rows = []
                for tp in result["descriptives"]:
                    desc_rows.append(
                        [
                            tp.get("variable", "?"),
                            f"{tp.get('n', '?')}",
                            f"{tp.get('median', 0):.4f}",
                            f"{tp.get('q25', 0):.4f}–{tp.get('q75', 0):.4f}",
                            f"{tp.get('mean', 0):.4f} ± {tp.get('std', 0):.4f}",
                        ]
                    )
                lines.append(
                    fmt_table(
                        ["時間點", "n", "中位數", "IQR", "Mean ± SD"],
                        desc_rows,
                    )
                )

            posthoc = result.get("posthoc", [])
            if posthoc:
                lines.append("\n## Post-hoc 配對比較 (Bonferroni 校正)")
                ph_rows = []
                for ph in posthoc:
                    adj_p = float(ph.get("p_adjusted", ph.get("p_value", 1.0)))
                    pair_sig = "✅" if adj_p < alpha else "—"
                    ph_rows.append(
                        [
                            ph.get("pair", "?"),
                            ph.get("n_pairs", "?"),
                            ph.get("case_strategy", posthoc_case_strategy),
                            f"{ph.get('statistic', 0):.1f}",
                            f"{ph.get('p_value', 1.0):.6g}",
                            f"{adj_p:.6g}",
                            f"{ph.get('effect_size', 0):.3f}",
                            pair_sig,
                        ]
                    )
                lines.append(
                    fmt_table(
                        ["配對", "n", "case", "W", "p (raw)", "p (adj)", "r", "Sig"],
                        ph_rows,
                    )
                )
                lines.append(
                    f"\n**[S-002]** {len(posthoc)} 個配對比較採 Bonferroni 校正 "
                    f"(family α={alpha:.4f}; per-comparison α={alpha / len(posthoc):.4f})。"
                )

            lines.append(
                "\n**[S-001/S-005]** 個別時點描述與實際檢定 case set 必須分開報告；"
                "啟發式缺失分類不能證明 MCAR 或排除 MNAR，並應與最新 readiness 診斷併讀。"
            )
            if plausibility_notes:
                lines.append("\n## 資料合理性防護")
                for note in plausibility_notes:
                    lines.append(f"- {note}")

            rendered = "\n".join(lines)
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            store = ArtifactStore(project.artifacts_dir)
            stem = "repeated_measures_" + "_".join(
                _safe_filename_token(variable) for variable in var_list
            )
            phase_dir = project.artifacts_dir / PipelinePhase.EXECUTE_EXPLORATION.value
            json_name = _unique_phase_artifact_filename(
                phase_dir,
                _shorten_artifact_filename(phase_dir, f"{stem}.json"),
            )
            md_name = _unique_phase_artifact_filename(
                phase_dir,
                _shorten_artifact_filename(phase_dir, f"{stem}.md"),
            )
            record = {
                "dataset_id": dataset_id,
                "variables": var_list,
                "alpha": alpha,
                "posthoc_case_strategy": posthoc_case_strategy,
                "subject_variable": subject_variable,
                "markdown_artifact": md_name,
                "result": result,
                "created_at_ns": time.time_ns(),
            }
            record["receipt_sha256"] = digest(record)
            rendered += f"\n\nReceipt SHA256: {record['receipt_sha256']}"
            json_path = store.save(PipelinePhase.EXECUTE_EXPLORATION, json_name, record)
            md_path = store.save(PipelinePhase.EXECUTE_EXPLORATION, md_name, rendered)

            summary_label = "W" if len(var_list) == 2 else "χ²"
            _auto_log_decision(
                "run_repeated_measures",
                {
                    "variables": var_list,
                    "alpha": alpha,
                    "posthoc_case_strategy": posthoc_case_strategy,
                    "subject_variable": subject_variable,
                },
                f"{analysis_label} 檢定: {len(var_list)} 個重複測量時間點",
                f"{summary_label}={stat:.3f}, p={p:.6f}, effect={effect:.3f}"
                + (f"; {plausibility_summary}" if plausibility_summary else ""),
                artifacts=[json_path.name, md_path.name],
            )

            return rendered + f"\n\n**Artifacts:** {json_path.name}, {md_path.name}"

        except Exception as e:
            log_tool_error("run_repeated_measures", e)
            return fmt_error(f"重複測量分析失敗: {e}")
