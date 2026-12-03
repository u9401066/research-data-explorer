# Research Data Explorer

**Research Data Explorer (RDE)** is a code-backed MCP server and VS Code harness for auditable exploratory data analysis. It is built for real research datasets where the agent must show its work: intake decisions, schema assumptions, analysis planning, execution artifacts, deviations, report readiness, and audit evidence.

RDE helps agents collaborate on clinically meaningful, reproducible research reports without writing extensive ad hoc analysis code. Agents remain free to propose hypotheses, question assumptions and develop alternative analyses; the harness records execution and protects the boundary between exploratory evidence and formal conclusions. Publication readiness still requires expert review.

**Live workflow site:** <https://u9401066.github.io/research-data-explorer/>

![Agent ideas become evidence through MCP tools, analysis contracts and review](docs/assets/evidence-chain.svg)

## Clinical research without extensive custom code

- The legacy local-method adapter covers risk ratios/odds ratios/risk differences, diagnostic accuracy, exact McNemar tests, Bland–Altman agreement, Cohen's kappa, GEE and random-intercept mixed models. See [methods, assumptions and uncertainty](docs/clinical-methods.md).
- Long-form paired comparisons join by **subject ID**, not row order. Every outcome records its analyzed case set; repeated-measures contrasts distinguish complete-cohort and pairwise-complete denominators.
- Analysis completeness means distinct required plan entries backed by successful artifacts, not a count of repeated tool calls. Reports retain failed analyses and missing uncertainty as limitations.
- Agents can supply their own hypotheses through `agent_proposals`. Autoresearch retains unsupported ideas as **recorded, not executed**, separates branches from primary findings, and never ranks scientific merit by statistical significance. See [design and research-agent references](docs/autoresearch-design.md).
- Official [MCP SDK v2 integration](docs/mcp-v2.md) supplies structured results, explicit tool annotations, workflow resources, prompts and server-resolved context. The [50-tool review](docs/tool-review.md) states exactly what is verified.

```mermaid
flowchart LR
  Q[Agent: research question] --> C[Design and case-set contract]
  C --> E[MCP: reproducible execution]
  E --> R[Estimates, uncertainty and artifacts]
  R --> H[Researcher: review claims]
  Q --> B[Alternative hypotheses]
  B --> X[Exploratory branch]
  X --> H
  H -->|Explicit plan amendment| C
```

An audit pass measures the implemented workflow checks. It does not certify study design, clinical validity, absence of bias, or acceptance for publication.

## Current Code-Verified Snapshot

Version **0.6.0** adds five bounded native clinical families to the existing data-preparation and analysis workflow: [PMM multiple imputation](docs/imputation-study.md), [binary stratified CMH/MH odds ratios](docs/stratified-study.md), [independent continuous Welch noninferiority](docs/noninferiority-study.md), [fixed 1:1 propensity matching](docs/matching-study.md), and [baseline target-trial protocols](docs/target-trial-source-validation.md). The live catalog contains **25 families and 80 MCP tools across 17 modules**. Discover the full family contract, inspect the exact source/specification, approve and lock it, then execute that same specification.

These methods retain population ledgers, immutable numerical receipts, source-bound tables/figures and report/replay checks. Matching targets the retained matched-treated population with approximate pair-cluster inference; TTE requires approved preparation evidence and complete fixed follow-up. Neither name implies unrestricted ATT estimation, dynamic-treatment TTE, validated clinical assumptions or reproduction of published articles. Full scope and release-check boundaries are recorded in [0.6.0 native validation](docs/release-0.6.0-validation.md). Workbench/Qwen study acceptance is separate. The authoritative publication record and downloadable assets remain [GitHub Releases](https://github.com/u9401066/research-data-explorer/releases).

The 2026-10-19 report changes keep nested figure paths and complete main/sensitivity coefficient tables, derive interpretation from approved roles, and distinguish planned Table 1 evidence from a generic policy requirement. A separately regenerated saved-evidence DOCX passed platform visual review without rerunning the model or replacing the original failed report. The native suite is sealed at 1,844 passed, zero failed/skipped and five optional vendor tests deselected. The paired Qwen v5 completed its primary analysis and prespecified sensitivity branch; numerical, full-report and subsequent saved-study UI checks were accepted for the recorded synthetic scope. The [pre-release acceptance record](docs/release-0.6.0-validation.md) keeps the actual model runtime, later Workbench Canvas fixes and original failures distinct. Deployment and publication evidence belongs to the release record; package checks alone do not establish study or public availability.

The following baseline records retain their original scope.

Version 0.5.2 adds [typed Canvas transitions](docs/canvas-workflow.md). Baseline 0.5.1 verification on 2026-10-12: **1,085 Python tests passed,
81 explicitly skipped**; Ruff, 40 extension tests and the wheel/sdist/VSIX payload
audit passed. At that baseline, the inventory contained **77 tools across 17 modules**.
The project-independent [analysis catalog](docs/analysis-catalog.md) groups the
then-current research surface into 20 families. Call `get_analysis_catalog()` for discovery,
then request one family for native schemas, prerequisites and limitations.
[Governed data preparation](docs/DATA_PREPARATION.md) now covers immutable multi-table
rules, partial linkage, cohort/time windows, case and denominator review, typed
analysis bundles and per-value provenance. Predeclared truth is checked against
independent SQL. A real Workbench/Harness run prepared 160 synthetic patients,
completed RDE analysis and an autoresearch branch with the same fixed data version,
and preserved all 392 primary artifact hashes while browsers disconnected.
Synthetic engineering validation does not establish real clinical linkage validity.

The 0.5.4 native [Data Aggregation](docs/DATA_AGGREGATION.md) contract makes that
preparation workflow discoverable through ten native methods and immutable typed
compose/patch/read/preview/diff operations. Agents can correct a specific relation,
window or feature and inspect exact denominators/source members instead of generating
custom code or repeatedly replacing the whole recipe. Preview readiness does not
authorize a prepared-data release or establish clinical validation. Software
publication status and exact tags are recorded in GitHub Releases.

Historical version 0.5.0 verification on 2026-10-01: **595 Python tests passed**,
including real Arial exports for four journal presets across eight study variants;
five optional tests were explicitly skipped. Ruff and pre-commit passed.
The survival publication commit also passed 40 extension tests and VSIX packaging.
Publication editions preserve the original study and plotting data, support edited
English captions with Chinese explanations, and retain source, font and output
hashes. See [publication figures and configured fonts](docs/publication-figures.md).

Research Workbench exercised four presets against saved WDBC, PEFR and synthetic
rating studies: 14 figures and 84 browser downloads, desktop/mobile rendering,
unchanged plotting CSVs, embedded PDF fonts and actual LLM report reading.
These checks do not certify clinical interpretation or editorial acceptance.
Survival and competing-event figures now include every group and panel, shared
complete-case flow, KM censor marks, risk counts, Cox forests and PH diagnostics.
Public heart-failure/PBC browser runs completed four real CPU exploration branches;
three saved-study editions produced 26 figures and 156 verified browser downloads
without changing estimates or plotting CSVs. All 17 primary PNGs, 26 edition PNGs,
16 additional branch PNGs and three PDF renditions were visually reviewed.

The survival publication [main CI](https://github.com/u9401066/research-data-explorer/actions/runs/36854106394)
passed Python quality (562 passed, 33 skipped, five vendor tests deselected),
extension quality and four OS/architecture installation smokes. Journal-font
checks skipped in CI passed locally with the configured Arial fixture; the optional
vendor job was skipped. Formal LAN survival verification reproduced the development
numerical receipts, all 29 plotting/result CSVs and 47 primary/branch PNGs exactly;
three journal editions added 26 identical PNGs and 156 verified browser downloads.
All 4,744 files in the resulting 35 projects passed an HTTP byte/hash/ownership audit.
LLM interpretations still required human correction; the Workbench QA ledger distinguishes
original answers from subsequent corrections. The historical tagged-release scope remains in the
[release workboard](docs/release-0.5.0-plan.md).

This README is aligned with the current implementation, not only the older prose docs:

| Contract area | Current implementation source | What it says |
| --- | --- | --- |
| Public workflow | [src/rde/application/pipeline/__init__.py](src/rde/application/pipeline/__init__.py) | 13 phases, `phase_00_project_setup` through `phase_12_auto_improve` |
| MCP server registration | [src/rde/interface/mcp/server.py](src/rde/interface/mcp/server.py) | 17 tool modules on official SDK v2 `MCPServer`; [protocol details](docs/mcp-v2.md) |
| MCP tool surface | [src/rde/interface/mcp/contracts.py](src/rde/interface/mcp/contracts.py) and [vscode-extension/package.json](vscode-extension/package.json) | 80 tools, explicit effect/gate metadata, structured output and live inventory tests |
| Agent control contract | [.github/agent-control.yaml](.github/agent-control.yaml) | phase controls, override flags, audit paths, delegation, UX harness, readiness goals |
| VSIX harness | [vscode-extension/src/extension.ts](vscode-extension/src/extension.ts) and [vscode-extension/package.json](vscode-extension/package.json) | MCP server provider, `@rde` chat participant, commands, Codex config helper, optional automl check |
| Report readiness | [src/rde/interface/mcp/tools/report_tools.py](src/rde/interface/mcp/tools/report_tools.py) | `minimum_complete`, `academic_ready`, `production_ready`, publication bundle, semantic quality, core-goal audit |

## What RDE Solves

Traditional EDA is often difficult to review because method changes are buried in notebooks, intermediate assumptions disappear, and reports do not explain why a method was chosen or changed.

RDE makes the agent behave more like a traceable analysis operator:

1. It creates a project-scoped artifact store before touching data.
2. It runs intake checks before loading datasets, including format, size, and PII gates.
3. It builds a schema registry and profile before planning analyses.
4. It requires explicit user confirmation for concept alignment and plan ideation.
5. It locks an analysis plan before governed Phase 8 execution.
6. It writes decisions and deviations to append-only logs.
7. It blocks polished reports unless readiness, publication bundle, and core-goal checks pass or the caller explicitly allows incomplete output.

## What It Is Honest About

Relational clinical exports require the explicit [data-preparation workflow](docs/DATA_PREPARATION.md) before analysis. Ordinary multiple-file intake and source hashes alone do not establish patient/encounter/lab/medication joins, partial-linkage quality or the participant denominator. Native preparation now supports directly keyed relations, per-unit aggregation, cohort/time rules and a reviewed, traceable release; arbitrary multi-hop/probabilistic linkage and clinical identity verification remain outside its contract. Existing paired and longitudinal methods consume the resulting prepared table. The [2026-10-12 boundary audit](docs/relational-data-boundary.md) records the earlier gap, not the current capability inventory.

RDE can govern standard, template-friendly analysis families: descriptive summaries, Table 1, group comparisons, correlation/collinearity review, repeated-measures summaries, common figures, adjusted local models, ROC/AUC, basic power analysis, Kaplan-Meier summaries, Cox regression when feasible, and lightweight propensity scoring.

Specialized methods that depend heavily on study design still need custom integration or human methodology review. RDE should not pretend that an imagined method is implemented just because an agent can describe it.

## Architecture

RDE follows a DDD layout:

```text
Interface MCP tools -> Application use cases -> Domain models/policies/services <- Infrastructure adapters
```

The runtime control layers are:

| Layer | Code | Responsibility |
| --- | --- | --- |
| Policy and agent contract | [AGENTS.md](AGENTS.md), [.github/copilot-instructions.md](.github/copilot-instructions.md), [.github/agent-control.yaml](.github/agent-control.yaml) | Tell agents what they may do and which gates are authoritative |
| Pipeline state machine | [src/rde/application/pipeline/__init__.py](src/rde/application/pipeline/__init__.py) | Enforce prerequisites, user-confirmed phases, artifact gates, and plan lock |
| MCP tools | [src/rde/interface/mcp/tools](src/rde/interface/mcp/tools) | Execute project, intake, profiling, planning, analysis, branch, UX, report, and audit operations |
| Decision logging | [src/rde/application/decision_logger.py](src/rde/application/decision_logger.py) | Preserve append-only decision and deviation records |
| Analysis engines | [src/rde/infrastructure/adapters/scipy_engine.py](src/rde/infrastructure/adapters/scipy_engine.py), [src/rde/infrastructure/adapters/analysis_delegator.py](src/rde/infrastructure/adapters/analysis_delegator.py) | Run local-lite statistics first, delegate heavy workflows to automl-stat-mcp when available |

## MCP Tool Surface

The 0.7.8 experimental candidate shows a rejected inline reference against the next authoring menu. The model sees which cards are available, how many fit and which earlier selections still support untouched sentences. Each reference points to exact codepoints in the prior author text. [Manuscript protocol](docs/analysis-catalog.md#resident-descriptive-manuscripts)

The 0.7.7 experimental candidate records the original predicate and target of explicit sampling limitations on each exploration and author action. Claims of representativeness still require an appropriate sampling basis.

In the 0.7.6 experimental candidate, counted partitions of the approved grouping variable link to the original group estimates. The review saves codepoint offsets for the authored codes and the count. Separate measurements still require their own evidence.

In the 0.7.5 experimental candidate, `resident_exploration` can review a resident-authored manuscript one paragraph at a time. A targeted edit preserves two written sentences or gives the author one slot to restore the missing sentence count. Six source-bound observations provide the aggregate statistics. An explicitly named statistic next to a scalar placeholder is checked against its native field before acceptance. A failed numeric citation identifies its first unmet condition for each candidate card. A companion index locates native values, units and artifact revisions. Workbench hosts the model and archives its actions and independent scientific reviews. [Manuscript protocol](docs/analysis-catalog.md#resident-descriptive-manuscripts) · [Archived resident studies](https://github.com/u9401066/research-workbench/tree/work/bonsai-reviewed-research-20261126/studies/2026-11-26-medical-exploration/resident)

The current implementation exposes 80 MCP tools across 17 modules:

| Module | Count | Tools |
| --- | ---: | --- |
| `protocol_tools.py` | 9 | `get_analysis_catalog`, `get_workflow_contract`, `validate_workflow_connection`, `read_artifact`, `research_plan`, `get_dataset_version`, `data_preparation`, `resident_exploration`, `review_research_action` |
| `project_tools.py` | 5 | `init_project`, `get_pipeline_status`, `get_decision_log`, `get_deviation_log`, `log_deviation` |
| `discovery_tools.py` | 4 | `scan_data_folder`, `load_dataset`, `run_intake`, `build_schema` |
| `profiling_tools.py` | 2 | `profile_dataset`, `assess_quality` |
| `plan_tools.py` | 4 | `align_concept`, `propose_analysis_plan`, `register_analysis_plan`, `check_readiness` |
| `analysis_tools.py` | 8 | `suggest_cleaning`, `apply_cleaning`, `analyze_variable`, `compare_groups`, `correlation_matrix`, `generate_table_one`, `run_advanced_analysis`, `run_repeated_measures` |
| `prediction_tools.py` | 1 | `run_prediction_study` |
| `descriptive_tools.py` | 1 | `run_descriptive_study` |
| `clinical_tools.py` | 3 | `get_target_trial_contract`, `inspect_clinical_study`, `run_clinical_study` |
| `sample_size_tools.py` | 5 | `draft_sample_size_plan`, `get_sample_size_plan`, `approve_sample_size_plan`, `run_sample_size_plan`, `render_sample_size_publication` |
| `evidence_tools.py` | 5 | `evidence_arm_preparation`, `import_evidence_source`, `get_evidence_source`, `render_evidence_study`, `render_evidence_publication` |
| `genomics_tools.py` | 4 | `import_genomics_source`, `get_genomics_source`, `render_genomics_study`, `render_genomics_publication` |
| `publication_tools.py` | 3 | `get_publication_presets`, `render_publication_figures`, `render_branch_publication` |
| `branch_tools.py` | 13 | `open_exploration_branch`, `suggest_branch_experiments`, `run_branch_experiment`, `evaluate_branch`, `promote_branch_to_plan_amendment`, `discard_branch`, `get_exploration_board`, `start_autoresearch_run`, `get_autoresearch_status`, `stop_autoresearch_run`, `resume_autoresearch_run`, `run_autoresearch_next_task`, `run_autoresearch_queue` |
| `ux_tools.py` | 4 | `get_approval_card`, `get_harness_dashboard`, `build_artifact_index`, `get_blocker_playbook` |
| `report_tools.py` | 4 | `collect_results`, `assemble_report`, `create_visualization`, `export_report` |
| `audit_tools.py` | 5 | `run_audit`, `auto_improve`, `export_final_report`, `export_handoff`, `verify_audit_trail` |

## 13-Phase Workflow

Completed prediction, diagnostic and agreement studies can create immutable English
figure editions with Chinese explanations, journal presets and editable captions.
See [publication figures](docs/publication-figures.md) for Nature/PLOS specifications,
local font configuration and the source-preserving MCP contract.

[Paired and repeated studies](docs/paired-repeated-study.md) now retain explicit
within-person contrasts, paired effect intervals and subject resampling receipts.
Real MCP, public Orthodont data, independent R references and journal editions have
been verified. Workbench has a typed paired/repeated form; UI and deployment acceptance remain specific to the Workbench version and its recorded evidence, rather than being implied by native tests.

| Phase | Purpose | Representative tool/artifact |
| --- | --- | --- |
| 00 Project setup | Create project, artifact root, no-code harness bootstrap | `init_project`, `project.yaml` |
| 01 Data intake | Scan and guard raw files | `run_intake`, `intake_report.json` |
| 02 Schema registry | Load, type, profile, and assess data | `build_schema`, `schema.json` |
| 03 Concept alignment | Map research question to variables and roles | `align_concept(confirm=true)` |
| 04 Creative ideation | Generate candidate analyses and execution schedule | `propose_analysis_plan(confirm=false/true)` |
| 05 Plan completeness review | Check whether the method pool is too thin | `analysis_plan_review.json` |
| 06 Plan registration | Lock the analysis plan after confirmation | `register_analysis_plan(confirm=true)`, `analysis_plan.yaml` |
| 07 Pre-explore check | Check readiness, sample size, missingness, normality, collinearity | `check_readiness` |
| 08 Execute exploration | Run analyses, figures, cleaning, and branch experiments | `decision_log.jsonl` |
| 09 Collect results | Summarize results and publication deliverables | `collect_results`, `results_summary.json` |
| 10 Report assembly | Build EDA report, readiness artifacts, figure interpretation, claim provenance | `assemble_report`, `eda_report.md` |
| 11 Audit review | Grade adherence, method fit, report readiness, PII, reproducibility | `run_audit`, `audit_report.json` |
| 12 Auto-improve and handoff | Refresh final report and handoff package | `auto_improve`, `export_handoff`, `verify_audit_trail` |

## Harness Design

The harness exists so a no-code user can understand what the agent is about to do, what is blocked, and which artifacts support the answer.

| Harness feature | Tool | Artifact |
| --- | --- | --- |
| Approval card | `get_approval_card` | `phase_00_project_setup/approval_card.json`, `approval_card.md` |
| Dashboard | `get_harness_dashboard` | `phase_00_project_setup/harness_dashboard.json` |
| Artifact index | `build_artifact_index` | `phase_00_project_setup/artifact_index.json` |
| Blocker guidance | `get_blocker_playbook` | `phase_00_project_setup/blocker_playbook.json`, `blocker_playbook.md` |

These tools guide the user and the agent. They do not execute analysis, override PII gates, skip confirmations, or bypass plan lock.

## Report Readiness

RDE treats a report as a contract, not a Markdown side effect. The report layer evaluates:

- `minimum_complete`, `academic_ready`, and `production_ready` completion tiers
- publication bundle completeness
- data quality and raw-file coverage
- analysis depth, including multivariable and medical-analysis depth when applicable
- semantic report quality, including structured figure interpretation
- claim provenance for tables, figures, results, and external context
- core-goal audit dimensions such as data understanding, planning, traceability, report generation, no-code operation, and agent-friendly harness

`assemble_report` and `export_report` default-gate on `production_ready` unless `allow_incomplete=true` is passed explicitly.

## Visual Overview

![Overall Concept](docs/figures/01-overall-concept.svg)

![System Architecture](docs/figures/02-system-architecture.svg)

![Workflow Detail](docs/figures/03-workflow-detail.svg)

## Documentation Map

- Live workflow website: <https://u9401066.github.io/research-data-explorer/>
- Traditional Chinese guide: [README.zh-TW.md](README.zh-TW.md)
- Agent operational contract: [AGENTS.md](AGENTS.md)
- Governed multi-table input: [Data Preparation](docs/DATA_PREPARATION.md)
- Native rule editing, methods and trace: [Data Aggregation](docs/DATA_AGGREGATION.md)
- VS Code extension guide: [vscode-extension/README.md](vscode-extension/README.md)
- Product doctrine: [docs/product-doctrine.md](docs/product-doctrine.md)
- Machine-readable control manifest: [.github/agent-control.yaml](.github/agent-control.yaml)

## Using MCP Effectively

### 1. Start the RDE MCP server

Install dependencies first:

```bash
python3 -m pip install -e .
```

Run the server:

```bash
python3 -m rde
```

### 2. Optional: start automl-stat-mcp for delegated heavy analysis

VSIX users do not need Docker to complete the governed EDA path. RDE can run standard statistics plus local-lite adjusted models, ROC/AUC, basic power analysis, Kaplan-Meier summaries, and lightweight propensity scoring through Python dependencies bundled with the project.

The bounded native matching, weighting and survival families have their own Python contracts; they do not require the vendor merely because they concern propensity scores or survival. Start automl-stat-mcp for explicitly selected vendor/AutoML workflows. Its presence does not establish support for an unsupported estimator or authorize a different method; check the exact catalog binding and realized receipt.

```bash
cd vendor/automl-stat-mcp
docker compose --profile ml up -d
```

This enables delegated analysis such as:

- propensity score workflows
- survival analysis
- ROC/AUC analysis
- power analysis endpoints
- AutoML training jobs

### 3. Suggested VS Code MCP configuration

The minimal no-Docker configuration only registers RDE:

```json
{
  "servers": {
    "research-data-explorer": {
      "type": "stdio",
      "command": "python3",
      "args": ["-m", "rde"]
    }
  }
}
```

Add the optional vendor server only after automl-stat-mcp is running:

```json
{
  "servers": {
    "automl-stat-mcp": {
      "type": "sse",
      "url": "http://localhost:8002/sse"
    }
  }
}
```

### 4. Best practice prompt pattern

If you want the agent to stay inside the governed workflow, ask for work in phase-oriented terms. For example:

```text
I have a CSV file. Please use the full 13-phase auditable workflow.
Do not skip concept alignment or plan lock.
Use run_advanced_analysis only when Phase 7 is complete.
Log deviations if you need to change the plan.
```

## Recommended Operating Sequence

For a fully constrained run:

1. `init_project`
2. `run_intake`
3. `build_schema`
4. `profile_dataset`
5. `align_concept(confirm=true)`
6. `propose_analysis_plan(confirm=false)` to review a candidate; supply complete `clinical_options` for a typed clinical study rather than expanding it as generic EDA
7. `propose_analysis_plan(confirm=true)` after user review
8. For the bounded generic OLS policy, first read `register_analysis_plan(confirm=false)` and its applicability/errors; lock the same passing contract with `confirm=true, expected_review_sha256=...`. Typed families use their own exact contract
9. `check_readiness`
10. phase-8 analysis tools
11. `collect_results`
12. `assemble_report`
13. `run_audit`
14. `auto_improve`
15. `export_handoff`
16. `verify_audit_trail`

## Why Phase 3 and 4 Matter

This is the point where a research question becomes an auditable analysis contract.

`align_concept(confirm=true)` should at least pin down:

- the unit of analysis: patient, visit, specimen, procedure, or operator
- the exposure or grouping variable
- the primary and secondary outcomes
- the outcome type: continuous, binary, categorical, time-to-event, or repeated-measures
- adjustment covariates, subgroup variables, exclusion fields, and time-axis columns

`propose_analysis_plan(confirm=false)` creates a candidate for review. With complete `clinical_options`, it preserves that one typed study and its requirements; without them, the legacy general-EDA path produces a broader blueprint. After review, `propose_analysis_plan(confirm=true)` records Phase 4 confirmation. Neither mode independently establishes clinical appropriateness.

For the legacy general-EDA path without `clinical_options`, Phase 4 can produce a broader candidate set, review and repair it, and expand the initial proposal budget before presenting a blueprint, figures and execution schedule for confirmation. This is pre-lock ideation, not permission to execute every candidate. Register the reviewed subset under the applicable contract below. This expansion does not apply to a typed clinical proposal, change a locked plan, or authorize unsupported methods or branches.

Plan registration distinguishes contracts. For [bounded generic OLS evidence](docs/generic-evidence-policy.md), `confirm=false` is a read-only review of the exact proposed analyses, source, roles and settings: inspect `applicable`, `requires_revision` or `outside_policy`, and lock only the same passing portable review SHA. Six figures are an editorial recommendation, not a statistical requirement. Pure description stays in its own contract; mixing OLS with unsupported methods requires revision. Typed clinical, descriptive and prediction studies also retain their own requirements. The older unpinned general-EDA path can propose additional exploratory branches; its override option is not a fallback for a failed pinned or typed contract, nor proof of report readiness. A locked plan retains its execution schedule for Phase 8.

Typical analysis options to place in the Phase 4 plan:

| Analysis goal | Typical column structure | Recommended tool / method | What to lock in Phase 4 |
| --- | --- | --- | --- |
| Baseline description / Table 1 | one grouping column + multiple baseline variables | `generate_table_one` | grouping variable, included variables, overall/group display |
| Two-group or multi-group comparison | one group + one or more outcomes | `compare_groups`; with t-test / Mann-Whitney U / ANOVA / Kruskal-Wallis / chi-square / Fisher chosen by data type | group, outcomes, primary comparisons, multiple-comparison correction |
| Single-variable profiling | one variable | `analyze_variable` | variable name and whether it is descriptive or pre-inference screening |
| Correlation / collinearity review | multiple continuous or mixed variables | `correlation_matrix` with VIF warnings | variable set and whether high-collinearity variables should be screened out |
| Repeated-measures / before-after analysis | subject id + time/repeated-measure field + outcome | `run_repeated_measures` | subject id, time variable, primary outcome, paired/repeated setting |
| Adjusted or predictive modeling | outcome + exposure + covariates | `run_advanced_analysis` | outcome, primary predictors, adjustment set, model family such as logistic / linear / Cox / ROC / power |
| Learning-curve or operator performance analysis | operator + trial order + success / error | `run_advanced_analysis(analysis_type="learning_curve_cusum")` | operator, trial order, success definition, target success rate |
| Sensitivity or subgroup analysis | primary-analysis fields + subgroup or alternate coding | follow-up `compare_groups` or `run_advanced_analysis` | subgroup definitions, alternate variable definitions, required sensitivity checks |
| Visualization outputs | outcome + optional group / time | `create_visualization` | plot type, variables, grouping, filename convention |

For repeated measures, two timepoints use row-aligned Wilcoxon signed-rank analysis; three or more timepoints use a shared-complete-case Friedman omnibus test. Post-hoc comparisons can use either the same complete cohort or per-contrast pairwise-complete rows, and RDE records the observed count, analyzed-pair count, excluded count, and case strategy for every contrast. Paired-plot annotations use the same tie-aware SciPy method, while report regeneration keeps only the newest durable result for each variable set and one manifest entry per physical figure path.

Analysis ideation usually needs more than one layer of reasoning. A practical order is: frame the question first, inspect the data structure second, and only then choose methods and figures.

| Thinking layer | First question | Typical exit | RDE tools |
| --- | --- | --- | --- |
| Problem framing | Am I describing a variable, comparing groups, exploring relationships, or making adjusted/predictive claims? | Separate descriptive, comparative, associative, and modeling goals first | `build_schema`, `profile_dataset`, `align_concept` |
| Structure check | Is there a grouping variable, a time axis, repeated measures, or a clear outcome? Is the outcome continuous, binary, categorical, or time-to-event? | No comparator usually stays univariable; group leads to comparison; multivariable without a primary outcome leads to correlation; covariates or prediction needs modeling | `align_concept`, `check_readiness` |
| Method selection | Is the question “what does this look like”, “is A different from B”, “do X and Y move together”, or “does the claim hold after adjustment”? | `analyze_variable`, `compare_groups`, `correlation_matrix`, `run_repeated_measures`, `run_advanced_analysis` | `register_analysis_plan` |
| Figure planning | Which figure best supports the question: distribution, difference, relationship, or trajectory? | histogram / boxplot / violin / scatter / heatmap / line / paired / bar | `create_visualization` |
| Governance lock | What is primary vs secondary, and what are alpha, missing-data, fallback, and required outputs? | Build an auditable contract before Phase 8 | `register_analysis_plan(confirm=true)`, `log_deviation` |

A quick rule of thumb:

- Distribution checks only: one variable, no comparator, no time structure, no adjustment need, and the real goal is to understand shape, missingness, or outliers.
- Group comparison: there is a clear group or exposure and the question is whether A differs from B.
- Correlation: there is no treatment-outcome hierarchy yet and the goal is association structure or collinearity review.
- Advanced modeling: you need confounder adjustment, prediction, time-to-event, repeated structure, power/ROC/propensity, or sequence problems such as learning-curve CUSUM.

### Should figures be planned in Phase 4?

Yes. `create_visualization` currently supports `histogram`, `boxplot`, `scatter`, `bar`, `violin`, `heatmap`, `line`, and `paired`.

In practice, plan figure bundles rather than a single isolated chart:

- single continuous variable: `histogram` + `boxplot`
- group difference: `boxplot` or `violin`, and `bar` for categorical proportions
- multivariable relationship: `scatter` + `heatmap`
- time or before-after structure: `line` or `paired`
- if you want a simple “4-plot” concept, define it as a small figure bundle in the plan rather than expecting one built-in command to create all four views

In addition to analysis families, the plan should explicitly lock:

- primary and secondary endpoints
- alpha and multiple-testing strategy
- missing-data strategy
- fallback rules for non-normality or imbalance
- required tables, figures, and sensitivity outputs

Three concrete examples:

1. Distribution only
Question: I only want to understand the distribution, skewness, and outliers of creatinine.
Suggested path: `analyze_variable`, then `histogram` and `boxplot`.
At this stage you do not need `compare_groups` or `run_advanced_analysis`.

2. Two-group clinical comparison
Question: Are lactate and in-hospital death different between sepsis and non-sepsis groups?
Suggested path: `generate_table_one` + `compare_groups`. If age, SOFA, or other confounders must be adjusted for, escalate to `run_advanced_analysis`.
Figures: `boxplot` or `violin` for lactate, `bar` for mortality.

3. Operator learning curve
Question: Does success improve over trial order, and where does performance stabilize?
Suggested path: this is not a plain group comparison; Phase 4 should explicitly register `run_advanced_analysis(analysis_type="learning_curve_cusum")`.
Figures: `line` for the raw trend, with the formal evidence coming from the CUSUM artifact.

Without these planning phases, a fully governed Phase 8 execution path is not really established. If the method changes later, the deviation should be logged explicitly.

### When agents or subagents help

They can help with ideation, but they should not replace the governed workflow.

- `ask` or `Explore`: broaden candidate questions and analysis directions
- `architect`: translate those candidates into a Phase 3-4 contract
- `orchestrator`: split the work into profiling, methods, figures, and audit tasks
- `eda`: execute inside the governed pipeline after Phase 3-4 confirmation
- `audit`: review plan adherence and artifact completeness afterward

Switching agents or using a stronger reasoning model can improve the breadth of ideas, but it does not replace concept alignment, plan lock, or readiness checks. A robust pattern is to brainstorm broadly first, then write the approved subset back into the locked analysis plan.

### Method Coverage and Why the Agent Does Not Run Everything

RDE is not designed to exhaustively run every statistical method in the library. It is designed to select an appropriate method from a governed method pool.

At the moment, method coverage is best understood in layers:

- legacy general-analysis entrypoints include `compare_groups`, `analyze_variable`, `correlation_matrix`, `generate_table_one`, `run_advanced_analysis`, `run_repeated_measures` and `create_visualization`; typed clinical, descriptive and prediction studies use their dedicated entrypoints
- plan entry types and exact executable methods are different layers: read the current catalog method bindings and the registration schema rather than treating an old type count as method coverage
- the local Scipy/tableone/local-lite layer declares core and no-Docker advanced capabilities in the manifest
- the optional delegated automl layer declares heavy advanced capabilities in the manifest

These numbers should not be added together directly because they represent different layers: user entrypoints, plan types, local engine capabilities, and delegated capabilities. There is overlap, aliasing, and abstraction between them.

More importantly, the agent does not automatically run every possible method because:

- `compare_groups` is already expected to choose an appropriate test based on data type, group structure, normality, and pairing, rather than running t-test, Mann-Whitney U, ANOVA, Kruskal-Wallis, chi-square, and Fisher all at once
- Phase 3 through Phase 6 are meant to turn the research question into a governed contract before Phase 8 executes anything
- blindly running every possible method would inflate multiple comparisons, method drift, false positives, and audit noise
- in that sense, the system is intentionally selective, but only within the families that have actually been implemented, tested, and accepted by the plan schema; if a method family is not wired into the schema, delegator, or heuristics, it will not be adopted automatically in governed execution

So the issue is not that the agent cannot think of more methods. It is that governed execution intentionally refuses to treat “the agent can imagine it” as sufficient justification to run it.

### Implemented bounded exploration and pre-lock ideation

RDE already implements durable branch exploration and an application-level
`autoresearch` queue. The host agent supplies hypotheses and explicit analysis
contracts; RDE records and executes supported contracts under a confirmed,
locked Phase 8 plan and its readiness gate. This is an adaptation of bounded
experimentation, not an arbitrary-code or self-modifying research runtime.

- `open_exploration_branch`, `run_branch_experiment` and `evaluate_branch`
  retain branch identity, experiment artifacts and review decisions.
- `start_autoresearch_run` accepts `agent_proposals` and optional built-in
  suggestions, deduplicates identical contracts, and persists candidates,
  task/event history and task, branch, failure and time budgets.
  `run_autoresearch_next_task` or `run_autoresearch_queue` advances the queue;
  `get_autoresearch_status`, `stop_autoresearch_run` and
  `resume_autoresearch_run` expose its lifecycle.
- Each run pins schema, locked-plan and variable-role hashes plus the effective
  dataset versions: source identity, frame and cleaning lineage. Execution and
  resume recheck these baselines. Changed or missing baselines require a new
  reviewed run; previous evidence stays intact. Source-less inputs remain
  explicitly marked unavailable rather than acquiring verified source identity.
- Unsupported executors and idea-only work are **recorded, not executed**.
  Recorded, completed and failed task counts remain distinct; a completed queue
  does not prove completed analyses or a publication-ready study.
- Results do not automatically alter the primary plan or become confirmatory
  conclusions. `promote_branch_to_plan_amendment(confirm=true)` requires a fresh
  persisted branch audit, complete evidence and explicit confirmation. A small
  p-value or a high organizational score is not an acceptance criterion.

Scope remains explicit: locked `imputation`, `stratified`, `noninferiority`,
`matching` and `target_trial` studies have **no validated branch/autoresearch
contract**. Their queues cannot start, resume or execute through a substitute
raw-data analysis; historical evidence remains readable and active queues can
be stopped. A descriptive-only plan likewise does not authorize inferential
branches. Use the exact approved study bundle, or separately revise and review
an appropriate supported plan.

Pre-lock ideation is separate: the legacy general-EDA Phase 3–4 flow can propose
analyses, figures and sensitivity checks before the reviewed subset is registered
and locked. Typed clinical proposals retain their own exact requirements; neither
ideation nor the durable queue silently extends a typed contract. Use one writer
per project: queue leases are not distributed locks, and the time budget prevents
starting another task after expiry rather than preempting an in-flight fit.
See [autoresearch design and evidence boundaries](docs/autoresearch-design.md).

## Historical validation: 0.4.14

The following six validation records belong to release 0.4.14. They do not replace the current 0.6.0 checks linked above:

1. Unit and integration tests
   - Run focused contract and harness suites with `python -m pytest ...`
2. Live vendor contract tests
   - [tests/test_vendor_automl_contract_integration.py](tests/test_vendor_automl_contract_integration.py)
3. End-to-end dry runs through the external Codex/RDE MCP runtime
   - external Codex/RDE MCP runtime smoke: `python scripts/codex_rde_smoke.py --list-tools-only`
   - Quick Explore report smoke: `python scripts/codex_rde_smoke.py`
   - real-file governed smoke: `python scripts/codex_rde_smoke.py --data-file <path> --full-yolo`
   - pytest coverage: [tests/test_codex_support.py](tests/test_codex_support.py)
4. A real Excel governed full-yolo run with no Docker dependency
   - command: `python scripts/codex_rde_smoke.py --workspace .tmp\codex-full-yolo-final15 --data-file <real Excel file> --research-question "比較有無中線輔助對超音波施打動脈導管成功率、耗時與穿刺次數的影響，並探索操作者學習曲線" --full-yolo`
   - report artifact: `.tmp/codex-full-yolo-final15/data/projects/20260508_124523_codex-rde-full-yolo_bf7434f6/artifacts/phase_10_report_assembly/eda_report.md`
   - audit artifact: `.tmp/codex-full-yolo-final15/data/projects/20260508_124523_codex-rde-full-yolo_bf7434f6/artifacts/phase_11_audit_review/audit_report.json`
   - audit result: grade A, 130/130, `report_readiness=production_ready`, `core_goal_audit=9/9`, publication bundle `4/3` descriptive figures and `6/6` analytical figures
5. Cross-platform entrypoint checks
    - VSIX helper tests cover Codex MCP config generation/upsert, UTF-8 environment variables, and path handling.
    - CI now runs VSIX helper tests, bundled Python install-shape smoke, package, and package validation on Ubuntu, Windows, macOS Intel, and macOS Apple Silicon before release publishing.
    - MCP inventory smoke verifies the live Codex/RDE subprocess exposes the required tool surface.
    - The repository uses `pathlib`, Node `path`, inherited PATH/HOME/TEMP runtime variables, UTF-8 environment settings, and ASCII-escaped JSON/JSONL artifacts instead of shell-specific path assembly or ANSI-sensitive machine-readable output.
6. Multi-workbook / multi-sheet governed rerun
   - Project artifact: `data/projects/20260512_143801_kmu_spark_aki_multisheet_full_rerun_d626d6d9`
   - Derived master: 50 rows x 118 columns from two Excel workbooks and 19 worksheets, with each sheet classified as primary analysis, derived merge, QC/context, or excluded context.
   - Phase 8 coverage: 43 analyses, including univariate, bivariate, repeated-measures, adjusted regression, propensity/balance diagnostics, Table 1, and 27 report figures.
   - Audit result: grade A, 165/165, `report_readiness=production_ready`, structured figure interpretation harness present.

The no-Docker local-lite path now defaults away from slow or fragile heavy imports for large routine runs:

- Shapiro-Wilk is skipped for large univariate summaries and replaced with an S-001 large-sample advisory.
- Table 1 defaults to descriptive local-lite output; p-values and the `tableone` package are opt-in.
- Group comparisons, common chart annotations, high-dimensional logistic regression, and high-dimensional linear regression have local-lite fallbacks. Prospective sample-size planning uses a separate reviewed-assumption workflow; observed-effect post-hoc power is not an interpretation tool for non-significant results.
- Matplotlib figures use pure headless Matplotlib paths for common plots instead of requiring seaborn for the production report bundle.

The VSIX also auto-upserts Codex MCP configuration in `~/.codex/config.toml` on activation when a workspace is open. Use `RDE: Configure Codex MCP` to re-run that setup manually.

New projects created via `init_project()` now use sortable, human-readable folders in the form `data/projects/YYYYMMDD_HHMMSS_<project_name_slug>_<project_id>/`.
When launched from the VS Code extension, `init_project()` resolves this `data/projects/` root from the active workspace via `RDE_WORKSPACE`, not from the MCP server process cwd.

Relevant tests include:

- [tests/test_pipeline_integration.py](tests/test_pipeline_integration.py)
- [tests/test_analysis_delegation.py](tests/test_analysis_delegation.py)
- [tests/test_advanced_analysis_formatting.py](tests/test_advanced_analysis_formatting.py)
- [tests/test_vendor_automl_contract_integration.py](tests/test_vendor_automl_contract_integration.py)

## Known Limitations

At the time of writing:

1. `run_advanced_analysis` can delegate successfully when vendor contracts match the request shape.
2. Docker and automl-stat-mcp remain optional heavy engines; no-Docker VSIX/Codex runs use local-lite fallbacks for the core report path.
3. Some vendor payloads, especially direct model and AutoML submissions on specific datasets, may still fall back if vendor endpoints return HTTP 422.
4. The fallback is preserved as an artifact so auditability is not lost.
5. Specialized analyses outside the current schema, delegator, or vendor contract will often still require custom integration rather than a generic built-in tool.

Example fallback artifact:

- [data/projects/12aafc56/artifacts/phase_08_execute_exploration/advanced_analysis_automl.json](data/projects/12aafc56/artifacts/phase_08_execute_exploration/advanced_analysis_automl.json)

## Repository Layout

```text
src/rde/                         Core application
tests/                           Regression and contract tests
vendor/automl-stat-mcp/          Delegated heavy-analysis engine
data/projects/                   Per-project outputs and artifacts
                                New folders: YYYYMMDD_HHMMSS_<project_name_slug>_<project_id>
memory-bank/                     Project memory documents
```

## Development

Install dev dependencies and run tests:

```bash
python3 -m pip install -e .[dev]
python3 -m pytest -q
```

If you change workflow governance, update these together:

1. [SPEC.md](SPEC.md)
2. [CONSTITUTION.md](CONSTITUTION.md)
3. [AGENTS.md](AGENTS.md)
4. [.github/copilot-instructions.md](.github/copilot-instructions.md)
5. implementation and tests

If you use VS Code agent mode, keep [.vscode/settings.json](.vscode/settings.json), [.github/agents](.github/agents), and [.github/prompts](.github/prompts) aligned with those governance files.

## Extension Release

The VS Code extension release path now includes:

1. extension lint, test, and VSIX packaging in [.github/workflows/ci.yml](.github/workflows/ci.yml)
2. tag-driven publish automation in [.github/workflows/publish-extension.yml](.github/workflows/publish-extension.yml)
3. Apache-2.0 license files in [LICENSE](LICENSE) and [vscode-extension/LICENSE.txt](vscode-extension/LICENSE.txt)

Required GitHub secrets for automated publishing:

- `VSCE_PAT` for Visual Studio Marketplace
- `OVSX_PAT` for Open VSX
