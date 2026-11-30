# Research Data Explorer Agent Guide

Use RDE as a 13-phase auditable EDA harness for clinically meaningful, reproducible research. The execution contract supports scientific thinking; it does not constrain hypothesis generation or methodological criticism.

## Operating Contract

- Propose your own hypotheses with `agent_proposals`; keep unsupported ideas as recorded rather than pretending they executed. Branch promotion requires evidence review and explicit user confirmation, not statistical significance.
- Prefer reusable local clinical methods over extensive custom coding. Report subject-aligned case sets, excluded cases, effect estimates, uncertainty and limitations. Audit scores are not scientific quality certificates.

- The VSIX path is local-first for non-data-scientists: a user should not need Docker or analysis code to complete the core report flow.
- Treat automl-stat-mcp as optional. Use local-lite fallbacks for adjusted models, ROC/AUC, Kaplan-Meier, and lightweight propensity scoring when Docker is unavailable.
- Check `report_readiness.core_goal_audit`; `core_goal:*` gaps mean the run is not production-ready.
- Follow `.github/agent-control.yaml` when it is present in the workspace.
- Use the RDE MCP tools for dataset intake, schema, planning, execution, reporting, audit, and handoff.
- Treat Phase 3 concept alignment, Phase 4 creative ideation, and the combined Phase 5+6 review/plan lock as explicit confirmation gates.
- After Phase 6, any execution change outside the locked plan requires `log_deviation()`.
- The locked plan's `analysis_engine` (`local` by default) decides which engine runs. A locked automl-stat-mcp plan stops when that engine fails; using the local engine instead requires `engine_deviation_reason`.
- If `register_analysis_plan` proposes added analyses, the plan is not locked. Show them to the user, then repeat the same call with `expected_expansion_sha256` only after they agree.
- Releasing suspected PII requires a project, `allow_pii=true` and a `pii_release_reason` without personal data. It is recorded in `pii_release_log.jsonl` before loading.
- Decision and deviation logs live under `artifacts/phase_08_execute_exploration/`.
- Reports should cite artifact paths and explain statistical findings in plain language with technical values in parentheses.

## Full Report Flow

For raw relational tables, discover `data_preparation` with `op="contract"` and
inspect native source schemas first. Use its `aggregation_compose` and exact-reference
`aggregation_patch` operations to edit specific rules, then inspect hash-pinned
`aggregation_preview`/`aggregation_read` evidence. Keep unknown definitions explicit;
do not replace this stage with code or whole-specification retries. Preview readiness
does not authorize release. Complete draft/review/approve/release/bundle before
prepared intake; automated review remains `clinical_validation="not_performed"`.

`init_project` -> `run_intake` -> `build_schema` -> `align_concept(confirm=true)` -> `propose_analysis_plan(confirm=false)` -> review Phase 4 artifacts -> `propose_analysis_plan(confirm=true)` -> `register_analysis_plan(confirm=true)` -> `check_readiness` -> execute planned analyses -> `collect_results` -> `assemble_report` -> `run_audit` -> `auto_improve` -> optional `export_final_report` / `export_handoff`.

## Codex Support

Codex should use the RDE MCP server directly. The VSIX auto-upserts `~/.codex/config.toml` on activation and via the `RDE: Configure Codex MCP` command when a workspace is open. Repo developers can also run `python scripts/configure_codex_mcp.py --apply`. Verify with `python scripts/codex_rde_smoke.py --list-tools-only` and `python scripts/codex_rde_smoke.py`; use `--data-file <path> --full-yolo` for a governed real-file smoke. If `init_project` or other RDE tools are missing from the MCP registry, reload/restart the MCP host instead of replacing RDE with shell-based analysis.

## Agent Coverage

- Copilot: `.github/copilot-instructions.md`, `.github/agents`, `.github/prompts`.
- Codex: this `AGENTS.md` plus `.codex/skills`.
- Cline: `.clinerules` and `.clinerules/workflows`.

## Prospective sample-size design

Use `draft_sample_size_plan` → `get_sample_size_plan` → explicit human review and
`approve_sample_size_plan` → `run_sample_size_plan`. Keep assumptions and approval
hashes fixed. No patient dataset or EDA phase advancement is required or implied.
`render_sample_size_publication` only renders saved numerical receipts.
Do not use observed-effect post-hoc power to interpret a nonsignificant result.

## Typed canvas transitions

Discover `get_workflow_contract.canvas_contract` and use `validate_workflow_connection`
for topology checks. Host-derived identity, ancestry and approval remain mandatory;
compatibility does not grant execution permission. A direction below analysis cannot
reset the phase to prospective sample-size planning. Use explicit protocol revision
or appended research questions and fresh approval; retain historical source edges.
