# Changelog

All notable changes to this project will be documented in this file.

The Python package and VS Code extension share the release version.

## [0.7.8] - experimental candidate

- New paragraph-v3 studies give the resident the actual evidence-card capacity and source-bound missing inline references when it revises a rejected draft. During a sentence edit, the feedback also identifies prior selections supporting unchanged sentences. The resident chooses its own revision. Existing study receipts retain their original protocol.

## [0.7.7] - experimental candidate

- Bind an explicit limitation to its own predicate, population target and author text. Independent statements and double negatives remain eligible for scientific rejection. Existing studies retain their original judgments.

## [0.7.6] - experimental candidate

- Verify a counted partition against the original group-estimates array. Each author action records the code and count spans, source pointer and hashes. Conflicting labels and counts trigger a targeted revision. Studies already opened keep their registered review protocol.

## [0.7.5] - experimental candidate

- Each targeted revision derives its permitted sentence count from the exact author bytes outside the selected slot. When no written sentence remains outside that slot, the author can supply two complete sentences within the existing 230-character paragraph budget. Removing a redundant third sentence remains possible.
- An invalid edit keeps the previous author text and evidence selections. Fresh jobs seal the policy at open. Existing jobs retain their original prompts and sentence edit rules. All scientific, evidence, attribution, publication and attempt gates still apply.

## [0.7.4] - experimental candidate

- Check an explicit statistic attached to a single native scalar, including parenthesized estimates and contrasts. Mismatches identify both author spans, the statistic and native pointer in sentence revision and revisit feedback. Existing open jobs retain the rules sealed at creation.

## [0.7.3] - experimental candidate

- New paragraph-v3 reviews locate each unmatched authored number and record the first unmet condition for each candidate evidence card. When the check involves a group contrast, the receipt includes the two source roles and the detected direction when available.
- Sentence edits receive the findings at their own sentence. The first full revisit receives up to three distinct earlier numerical spans. Previously opened jobs keep their sealed protocol, and numerical linking and release criteria are unchanged.

## [0.7.2] - experimental candidate

- New paragraph-v3 jobs retain the measured paragraph length, counted Han characters and distinct Han characters in revision feedback. A single-sentence edit receives a feasible replacement range computed from the text it must preserve. When one edit cannot reach the interval, the receipt records the available step and remaining budget.
- Scientific diagnostics keep their own source locations. The original 120–230 character publication rule, sentence boundaries and 12-attempt budget still apply. Earlier jobs replay under their recorded protocol.

## [0.7.1] - experimental candidate

- New paragraph-v3 runs record exact spans for quoted or enumerated category codes present in the observed grouping column and for parenthesized quantile method identifiers declared in the approved method definition. Numerical measurements retain their existing citation requirements.
- Native reviews locate the later occurrence of a repeated sentence. A revision receipt records whether prose or evidence presentation changed and whether the same candidate appeared in an earlier failed attempt.

## [0.7.0] - experimental candidate

- `paragraph-v3` adds typed action purposes and fields, five compact native summaries, structured author-selected evidence and a separate editorial veto. Each repair targets an identified sentence, and exhausted paragraphs can be revisited after the first pass. [Revision and review contract](docs/analysis-catalog.md#typed-authoring-and-independent-editorial-feedback)
- New v3 runs distinguish follow-up questions from independent checks and seal a twelve-attempt limit. Reviews verify Chinese numeric expressions, claim substrings and evidence scope. Compact paragraph and sentence schemas bound revision size.
- The opt-in `paragraph-v2` protocol lets a resident author and revise twenty short paragraphs across five chapters. Each action and revision has separate feedback and replay. Assembly retains model-authored text, its raw UTF-8 hashes and the bindings used to render each citation.
- Six native observations cover missingness, group summaries, quartiles, sample variability, completeness percentages and signed mean/median contrasts. A companion index binds every card to its statistic, units, unrounded value, JSON pointer and artifact revision. [Manuscript protocol](docs/analysis-catalog.md#resident-descriptive-manuscripts)

## [0.6.2] - experimental

- MCP responses carry a per-delivery input digest, invocation ID, source and artifact identities, and error disposition. The new read-only `review_research_action` verifies quoted scalar claims against JSON pointers in project-owned, hash-pinned artifacts before the next model turn. Feedback identifies issues without supplying manuscript text.

### Audit integrity

- New decision and deviation log entries are hash-chained, with the latest digest kept in a separate head file. Edits, deletion, reordering and truncation stay detectable after a restart (H-010). Entries written earlier are reported as `legacy_unverified`. The chain has no secret key, so it cannot stop someone who can rewrite both files.
- When automl-stat-mcp fails and the local engine is used instead, the failure type and HTTP status are kept in the tool output, artifacts and decision log. Response bodies and messages that could quote data are left out.

## [0.6.1] - 2026-10-19

### Windows persistence

- Preserve immutable plan/execution receipts on Windows without unsupported directory fsync; flush copied artifacts through writable, non-truncating handles. POSIX error handling stays strict.
- Add native Windows CI for Unicode sealed writes, immutable replay and byte-preserving artifact flush. Directory power-loss durability is not claimed equivalent across platforms.
- Regenerate the current source catalog; research methods, approvals and historical results remain unchanged. See [Windows persistence](docs/windows-persistence.md).

## [0.6.0] - 2026-10-15

### Bounded native clinical methods

- Add Python PMM multiple imputation for independent continuous/binary variables, Gaussian/binomial models, Rubin covariance and explicitly asymptotic Wald inference. Preserve observed cells, every completed dataset, case ledgers, diagnostics and immutable artifact inventories; no MNAR, multilevel or small-sample MI claims.
- Add binary stratified CMH, common Mantel–Haenszel OR and homogeneity diagnostics with fixed strata and complete-case accounting; add independent continuous Welch noninferiority with a prespecified margin, direction, population and one-sided decision contract. Unsupported binary/survival NI and generalized/exact CMH remain explicit.
- Add fixed 1:1 no-replacement logit-caliper matching with maximum-cardinality/minimum-distance assignment, original and matched population ledgers, balance/overlap diagnostics and approximate pair-cluster CR1 t inference. The estimand is the retained matched-treated population, not automatically all-treated ATT.
- Add baseline point-treatment target-trial protocols that reuse native weighting. `get_target_trial_contract` returns verified approved-preparation bindings; time-zero, baseline availability, complete fixed follow-up, source/release/trace closure and outcome-blind eligibility are checked. Dynamic strategies, time-varying treatment, CCW and incomplete follow-up remain unsupported.

### Exact plans, replay and reporting

- Include complete saved general-model coefficient, uncertainty and case tables plus source-verified numerical-only sensitivity branches in formal reports. Preserve nested figure paths in DOCX exports; distinguish an optional Table 1 from a present table, and keep unused schema columns outside the confirmed research focus. Report regeneration verifies retained evidence without refitting or altering old studies.
- Preserve full typed clinical options through inspect, proposal confirmation, plan registration, execution and reporting. Legacy analysis/cleaning and unsupported autoresearch entries cannot bypass locked method/missingness/multiplicity rules.
- Revalidate current sources and every frozen numerical/table/figure artifact before execution-key replay. Cached results cannot silently refit, repair missing artifacts or adopt a new specification.
- Bind every clinical inspection and newly registered plan to original source bytes plus the complete loaded frame, sheet, parser format and privacy provenance. Cached inspection/registration cannot return an old success after source or locked-plan changes. Preserve the formal assisted-intake source-protection fixes.
- Seal the complete clinical artifact inventory independently of the editable study record, including reports, result tables, all publication formats, MI completed data and TTE source/protocol evidence. Missing-plus-unlisted files and duplicate inventory entries fail reuse/readiness. Historical unsealed studies remain read-only; an explicit new study is required, without rewriting old receipts or retrospectively claiming validation.
- Produce source-bound native reports, DOCX and English SVG/PDF/300 dpi PNG/TIFF figures with Chinese explanations. Gaussian MI coefficients retain outcome-unit meaning even for binary predictors; matching/TTE reports preserve canonical treatment/outcome roles and cannot replace missing inference with empirical group contrasts.
- Synchronize 78-tool editor/guide inventories and `/advanced` TTE source discovery; update six EDA/report skills with live-contract routing and precise method boundaries. Native catalog coverage is 25 families, distinct from live-model or published-article reproduction.

- Add read-only exact-plan review and a shared, versioned evidence policy for bounded independent two-group/OLS plans. Six figures are a recommendation within this policy; approved figures, model diagnostics, exact denominators, estimates and confidence intervals are required. Rank-only plans without the relevant effect interval must be revised, not relabeled as OLS inference; other methods retain their own contracts.
- Derive analysis-depth roles from confirmed roles and explicit locked model targets/covariates. Descriptive variable lists and unassigned columns no longer become invented outcomes or covariates.
- Replay approved TTE prepared sources through the exact saved privacy transformation while retaining original typed rows, eligibility and trace evidence. Save both raw and research-view fingerprints; saved-policy loading and restart reject missing privacy keys without creating replacement keys or directories.

### Release verification

- Keep Python, VSIX and npm root lock metadata at 0.6.0. See `docs/release-0.6.0-validation.md` for actual local verification, optional-engine/platform limits and the separate Workbench acceptance boundary. Historical QA records remain unchanged; no publication is inferred from local packaging.

## [0.5.4] - 2026-10-15

### Approved research definitions and report rendering

- Render Markdown escapes as literal punctuation in Word and PDF/HTML text without interpreting escaped emphasis markers or altering inline/fenced code. Retain original research statements and numerical receipts unchanged.
- Interpret native survival figures by their recorded plot type and retained caption: distinguish population flow, cumulative incidence, Kaplan–Meier curves, risk counts, Cox estimates and PH diagnostics. Unmapped figures no longer receive guessed visual or inferential claims from their first variable.
- Preserve the exact approved research definitions, unverified assumptions, limitations and original researcher coding statements across catalog and execution projects. `research_plan(bind_execution)` verifies sealed plan/approval files, source identity and locked methods, saving immutable report evidence and a separate required-binding marker. Assembled and DOCX/PDF reports reverify this evidence; missing or changed records fail closed without refitting or rewriting historical results.
- Bind report provenance to the execution context and distinguish researcher statements from clinical validation. Read native variable-role envelopes correctly so metadata keys are not presented as study variables in the abstract.

### Complete descriptive figures

- Produce source-bound missingness and range/quartile graphics within the locked descriptive method, with English captions, Chinese explanations, 300 dpi PNG, vector PDF/SVG, TIFF and exact plot data. Identifier values are not plotted, declared units come from verified preparation releases, and no inferential fit or confidence interval is added.
- Seal numeric results before rendering; resume failed rendering without recomputing summaries, verify every delivered file and manifest on reuse, and report actual figure counts. Reject linked output targets and publish staged bytes without following external paths.

### Traceable prepared-data reports

- Bind report methods and denominators to the exact imported, approved preparation release. Verify the retained source/trace closure and intake identity before rendering declared units, keys, time windows, aggregation rules, sequential event/unit/subject counts, missingness statuses and receipt hashes in assembled and DOCX/PDF reports. Missing or changed evidence blocks these claims; automatic checks remain distinct from clinical validation.
- Evaluate collection readiness after saving the real results artifact and refresh assembly recommendations before rendering, so an existing results summary is not reported missing. Keep descriptive-only scope separate from unperformed inference checks.
- Render descriptive quantiles with readable precision without changing numerical receipts or saved analysis artifacts. Distinguish input rows from upstream preparation, preserve unresolved clinical questions, and render preparation tables as actual tables in PDF/HTML output.

### Native data aggregation

- Expose existing explicit-unit requirements in native JSON schemas and precise rule diagnostics, including identity conversions when source and target units match. Validation and computation semantics are unchanged; a declared conversion does not establish scientific correctness.
- Make all ten existing aggregation methods discoverable with input, window, missing-value, tie, cardinality and lineage rules. Distinguish whole-window `unique` from timestamp-based `first`/`last`; no new statistical engine or executable Python/SQL is introduced.
- Add immutable, source-bound candidate revisions and typed compose, local patch, read, preview and diff operations inside `data_preparation`. Stable relation/feature targets, exact base hashes, atomic validation, replay guards and restart-safe evidence prevent unrelated rules from being rewritten.
- Preserve precise rule/stage diagnostics and occurrence counts, including conflicting values and invalid lookup methods. Retain hash-pinned preview pages, exact cell source members and before/after outcome counts. Published drafts use the same evaluation, review and release gates; technical readiness never establishes clinical truth.
- Record sequential relation selection counts as event-to-unit pairs, distinct source records, analysis units and subjects. Keep these audit denominators separate from analysis columns and never count repeated events as people.
- Document native aggregation as a complete preparation part: method semantics, exact candidate/replay identity, typed local edits, paged preview/trace, outcome differences and release boundaries. Update host-specific EDA skills and canonical agent guidance without replacing host authorization rules; remove the obsolete whole-specification three-proposal workflow description.

### Accurate Cox report wording

- Label a one-predictor Cox model as unadjusted in Chinese reports, publication axes and bilingual captions. A categorical predictor with several encoded coefficients remains one source predictor; only models with multiple prespecified source predictors are described as adjusted. Numerical receipts and locked specifications remain unchanged.

### Automated preparation review

- Expose a machine-readable, SHA256-bound raw-source table schema through native inspection, including parser settings, ordered text columns and observed constraints. Keep literal missing tokens and lexical IDs intact; candidate keys remain unconfirmed. Distinguish this schema from the typed prepared dataset and downstream semantic classification.
- Add native `data_preparation(op="automated_review")` with an immutable technical-check receipt binding the exact project, plan, implementation, source bytes and retained files. Verify native output schemas and identifier roles, all included trace identities, population denominators and every CSV/typed output row.
- Permit explicitly attributed `automated_checks` approval only with the server-generated audit hash and its exact bounded unit sample; stale sources, altered evidence, quality blockers and unacknowledged warnings still fail. Automatic approval and release remain `clinical_validation=not_performed`, without claiming independent linkage recomputation or human review.
- Preserve automatic audit evidence through portable source bundles and restart. Manual data-manager and synthetic-oracle review retain their separate meanings. Prepared storage keeps explicit text/finite-number types; root dates and booleans are not silently converted or assigned clinical roles.

## [0.5.3] - 2026-10-14

### Discoverable analysis capabilities

- Add project-free, read-only `get_analysis_catalog`: six question-oriented groups and twenty analysis/workflow families. Lightweight summaries lead to complete per-family structural schemas, dispatcher selectors, input roles, outputs, limits and source references.
- Bind the complete declaration to a canonical hash and source/schema checks. A catalog entry is not a runtime health probe, semantic validation or execution authorization. External evidence/genomics computations remain external; RDE checks their receipts.
- Verify real dispatch aliases and exclude a declared legacy method without a handler. Native clinical/prediction validators, source locks and approval gates remain authoritative.
- Synchronize the 77-tool MCP, extension and documentation inventories.

### Research completion and reporting

- Scope descriptive report readiness and audit to the locked plan. A non-applicable publication bundle receives 0/0, while missing source/method/report evidence still fails.
- Render scoped readiness truthfully instead of calling every ready result production-ready.
- Align packaged EDA/report skills with exact execution evidence, complete report reading and host-owned authorization; candidate prose is not certified publication content.

## [0.5.2] - 2026-10-12

### Typed research workflow ports

- Publish `rde-canvas-v1` through the existing workflow contract and `validate_workflow_connection`. Explicit node outputs, accepted input types, stage facts and versioned revision/append relations support contextual host canvases without a second MCP server.
- Prospective sample-size drafts are rejected in locked or already-executed native analysis projects. A host must derive full ancestry and approval from persisted state; compatible ports do not authorize execution or overwrite historical evidence.
- Synchronize the 75-tool inventory, VSIX policies and user/agent guidance. Existing statistical engines and immutable results remain unchanged.

## [0.5.1] - 2026-10-12

### Governed data preparation and research recovery

- Add `data_preparation`: source inspection and candidate keys, advisory execution for agent repair, immutable drafts, denominator and case review, approval, release, complete typed source bundles, and row/cell provenance. Deterministic composite-key linkage aggregates each event table separately; partial exports, missing links, unavailable information and out-of-window records remain distinguishable.
- Preserve approved types, leading-zero IDs, literal missing tokens and original source closure through intake, isolated analysis workspaces and restart. Prepared datasets cannot be silently cleaned after release; revisions require new review and adoption. Independent SQLite fixtures compare every output value, and source/recipe/implementation changes invalidate stale approval.
- Persist native research plans, revisions, operation contracts and invocation checkpoints. Autoresearch binds the original effective data version and verifies sources and recorded cleaning on each resume/lease. The MCP inventory contains 74 tools.
- Sparse numeric summaries serialize an unestimable statistic as null rather than invalid JSON NaN.
- Two lexical numeric codes remain text but are correctly classified as a binary variable, allowing reviewed binary-group analyses without changing source values.
- These engineering controls preserve audit evidence; they do not certify real clinical linkage. Data managers still review individual records, key semantics and denominators.

### Added

- Source-bound publication figures for main-workflow Logistic, linear, binary-event and propensity analyses. Each invocation preserves its own numerical evidence, frozen plan, readable report and six-format figure bundle; journal/dictionary editions verify the retained closure without refitting. Main-workflow placement does not establish confirmatory status.
- Complete Chinese reading reports for saved Logistic, linear, binary-event and propensity-score analyses: all model terms, coding, case counts, intervals, fit diagnostics and signed balance statistics remain traceable to the original numerical receipt. English figure captions explain coding and weighting/matching methods without raw policy JSON.
- English publication exports for prediction figures: vector PDF/SVG, 300 dpi PNG/TIFF, full captions, plot data, font/renderer provenance and format-integrity checks. Chinese report explanations remain available.
- Explicit prediction study design, sampling and outcome definitions; sample-scoped calibration and predictive values, prespecified decision curves with paired pointwise bootstrap, complete Chinese prediction reports and CSV/figure deliverables. Training/holdout isolation and immutable-result recovery remain enforced.
- Prespecified survival studies through `inspect_clinical_study` and `run_clinical_study`: full-source eligibility review, KM/log-rank, tied competing-event cumulative incidence, adjusted Cox estimates, PH diagnostics, participant ledgers and complete Chinese reports.
- Source/specification-bound numerical receipts, renderer recovery without refitting, exact-plan execution and artifact-integrity report gates.

### Fixed

- Require propensity analysis at report assembly only when it belongs to the reviewed plan; the presence of a grouping column no longer adds an unrequested method after execution.
- Isolated autoresearch figures and visualization manifests by branch and experiment, preserving the primary report and earlier experiments.
- Rendered fitted regression coefficients / odds ratios and available confidence intervals instead of an unchanged outcome distribution for model figures.
- Honored the requested confidence level in local logistic and linear models; interval availability remains explicit for regularized fallbacks.


## [0.5.0] - 2026-09-16

### Website and distribution

- Rebuilt the bilingual homepage with clinical method filters, responsive navigation, accessible native SVGs, verified installation commands and preserved technical-guide deep links.
- Synchronized README, extension illustrations and canonical agent/rules assets with byte-level drift checks; published a per-tool review matrix covering all 50 MCP tools.
- Added 50 isolated MCP boundary tests, website contracts and release archive checks. Source distributions explicitly exclude workspace data; release payloads are checked against current Python sources and SVGs.
- Release tags now gate packaging on Python quality and four-platform VSIX smoke checks, and attach the verified wheel, source archive and VSIX to a GitHub release. Marketplace publication still depends on configured credentials.

### Fixed

- Fixed long-form paired comparison to join by an explicit subject key, reject duplicate occasions, and persist per-outcome case ledgers; unsupported/failed tests no longer fabricate p=1.
- Fixed analysis-plan coverage to count unique fully matched required tasks instead of repeated invocations, and contained artifact reads/writes within their phase directory.
- Preserved row identity in paired t tests and Wilcoxon signed-rank tests; asymmetric missingness can no longer pair measurements from different subjects after independent column-wise deletion.
- Aligned paired-plot Wilcoxon annotations with the same tie-aware SciPy implementation used by formal repeated-measures analyses.
- Prevented reruns from duplicating the same figure path or older versions of a repeated-measures artifact in regenerated reports.
- Prevented Phase 12 finalization from dropping non-CRBD Phase 10 sections, including project-specific multiplicity, longitudinal, limitation, and appendix narratives.
- Excluded Markdown alignment separators from Table 1 data rows so DOCX exports no longer contain a spurious `---` observation.
- Made the documented direct `python scripts/pipeline_guard.py ...` entrypoint import repository hooks reliably and emit UTF-8 output on Windows consoles.
- Raised the local logistic/regression fast-path thresholds (rows 200 -> 50000, columns 8 -> 15) so typical research-sized models are fitted with `statsmodels.Logit` and return real p-values instead of silently using the numpy ridge fallback without inference.
- Extracted odds-ratio 95% confidence intervals from the statsmodels logistic fit so covariate-adjusted results are publication-ready.

### Changed

- Opened autoresearch to host-agent proposals with deduplicated analysis contracts, fixed design snapshots, clinical argument forwarding, and explicit recorded/completed/failed outcomes.
- Removed implicit fast-model forcing, invented sample-support scores, and p-value-based promotion ranking. Complete evidence and human review remain required; null findings are not lower-quality evidence.
- Added seven local clinical methods with explicit case-set ledgers, confidence intervals, diagnostic denominators, model convergence checks, and durable report integration; failed fits no longer count as completed analyses or imply null findings.
- Migrated to official MCP Python SDK 2.2+, with dual-era client support, effect annotations for every tool, structured error status, thread-safe tool serialization, trusted workflow resolver, discoverable resources and a research prompt.
- Made missingness language conservative: the indicator screen now reports MCAR as "not rejected, not proven," checks missingness-by-group associations, retains the registered missing-data strategy, and requires per-analysis denominators and sensitivity review.
- Extended `run_repeated_measures` to support two-timepoint row-aligned Wilcoxon analyses and explicit complete-versus-pairwise post-hoc case strategies for three or more timepoints.
- Prioritized derived-variable provenance branches to the front of the common medical EDA suggestion list so a budget-truncated autoresearch run can no longer starve the branch that satisfies the `derived_variable_provenance` readiness requirement, closing the Readiness->Queue autonomous loop for multilevel plan-group designs.

### Added

- Added full tool-surface audit plus modern/legacy in-memory and stdio SDK v2 regression tests; VSIX tool inventory now includes `get_workflow_contract` (50 tools).
- Added durable repeated-measures JSON/Markdown artifacts with case-set ledgers, per-pair sample sizes, matched-pairs effect sizes, and report assembly integration.
- Added analyst-authored section preservation with a SHA-256 manifest so report regeneration remains complete without silently losing reviewed supplemental interpretation.
- Regression tests locking statsmodels-backed inference (p-values + 95% CI) for real-world model sizes, provenance-branch prioritization, and an end-to-end loop-integrity test proving a tight autoresearch budget still registers the derived-variable provenance artifact.

## [0.4.14] - 2026-05-12

### 0.4.14 Fixed

- Hardened VSIX MCP subprocess environments by preserving PATH/HOME/TEMP and platform-specific runtime variables, matching the cross-platform behavior needed for GUI-launched VS Code on macOS and uv cache/tool resolution on Windows.
- Replaced the VSIX validation script's `bash || powershell` fallback with an explicit platform dispatcher and ASCII status output to avoid noisy WSL/Git Bash failures or mojibake on Windows hosts.
- Installed `uv` in the Python quality CI job so Codex/RDE MCP smoke tests exercise the same subprocess entrypoint used locally and by the VSIX matrix.

### 0.4.14 Added

- Added Ubuntu, Windows, `macos-15-intel`, and `macos-14` VSIX smoke matrices to CI and extension publishing workflows, covering helper tests, bundled Python install-shape checks, VSIX packaging, and package validation before release publishing.
- Added `uvManager` regression coverage for PATH enrichment, inherited MCP runtime environment, uvx path derivation, and installed-tool discovery.

## [0.4.13] - 2026-05-12

### 0.4.13 Fixed

- Added raw workbook and worksheet coverage gates so production readiness cannot silently pass when multi-file or multi-sheet Excel inputs are only partially represented.
- Scoped Phase 7 readiness to locked Phase 6 plan variables and Phase 3 concept roles, preventing wide multi-sheet derived tables from triggering slow or irrelevant full-column prechecks.
- Treated locked Phase 6 execution schedule steps as part of the plan-adherence contract, so scheduled preparatory actions such as `apply_cleaning()` are not falsely logged as off-plan.
- Hardened formal DOCX/PDF exports with Word-safe image handling, report asset provenance, and figure preservation across Phase 10 and Phase 12 exports.
- Strengthened semantic report readiness so structured figure interpretation is required when a visualization manifest exists.
- Improved numeric-coded categorical handling and plausibility checks so variables such as sex/group indicators are analyzed semantically rather than treated as continuous measures.

### 0.4.13 Added

- Structured figure interpretation harness with evidence role, visual read, statistical support, caveat, reportable claim, and next-analysis fields.
- Multi-workbook/multi-sheet KMU SPARK AKI rerun artifacts and maintenance documentation for sheet-scope alignment, derived-table strategy, PubMed context, and report verification.
- Common medical EDA, derived-variable registry, and report asset contract services to support deeper autonomous analysis planning and report assembly.
- Regression coverage for raw workbook/sheet coverage, scoped readiness, scheduled plan adherence, semantic figure interpretation, report exports, and no-code/autoresearch harness depth.

## [0.4.12] - 2026-05-08

### 0.4.12 Fixed

- Reconciled live MCP phase gates with durable project artifacts so Codex/RDE tools can resume after session drift without weakening failed readiness or plan-lock checks.
- Changed `run_audit()` to diagnose stale or incomplete report contracts from project artifacts instead of being blocked by missing in-memory confirmation state.
- Hardened no-Docker local-lite execution for large routine clinical EDA: large-sample univariate summaries skip slow Shapiro-Wilk checks, Table 1 avoids fragile heavy imports by default, and group tests/post-hoc power use local fallbacks.
- Added pure headless Matplotlib paths for common histogram, scatter, bar, heatmap, and line figures so publication bundles can be generated without seaborn in the core report path.
- Added fast numpy-backed local-lite fallbacks for high-cardinality logistic and linear models when statsmodels would be too slow or unavailable.
- ASCII-escaped JSON/JSONL artifacts so Windows ANSI/CP950 readers do not corrupt audit JSON that contains CJK labels or status symbols.

### 0.4.12 Added

- `scripts/codex_rde_smoke.py --full-yolo` now runs the governed MCP flow from real data through audit and auto-improve, including approval/dashboard/artifact/blocker UX harness artifacts.
- Regression coverage for artifact-backed phase sync, failed readiness preservation, audit recomputation, no-SciPy/no-seaborn fallback paths, and high-cardinality local-lite models.
- Regression coverage for Windows ANSI-safe JSON and JSONL artifact reads.
- README/i18n release documentation now records the real Excel full-yolo validation evidence, no-Docker local-lite behavior, and cross-platform Codex/VSIX configuration expectations.

## [0.4.11] - 2026-05-07

### 0.4.11 Fixed

- Hardened MCP/VSIX bootstrap contracts so stale tool lists expose the full Phase 0-7 prerequisite chain and `/explore` no longer misdiagnoses a complete live tool surface as incomplete.
- Made Phase 4 creative ideation a true draft-then-confirm gate: `confirm=true` now confirms an existing blueprint instead of regenerating or overwriting the draft.
- `get_approval_card()` now returns actionable `init_project()` bootstrap guidance when no active project exists, matching the blocker playbook.
- Strengthened Windows UTF-8 handling for MCP stdout, Python hooks, and PowerShell hook stdin/stdout; transient hook state is archived instead of deleted.
- Sanitized report figure manifests and publication bundle counting so stale, escaped, or missing figure paths cannot be promoted into reports.

### 0.4.11 Added

- Clinical heuristic planning improvements for natural-language role inference, time-to-event candidates, survival analysis, complication/time outcomes, and ID-like sequence safeguards.
- Local-lite visualization fallback for group comparisons and advanced analyses so Docker/AutoML downtime still leaves reportable figure artifacts.
- VSIX package manifest coverage for the expected RDE MCP tool surface and regression tests for partial/stale MCP tool-list caching.

## [0.4.10] - 2026-05-07

### 0.4.10 Fixed

- Project auto-recovery now requires real Phase 1 `run_intake()` provenance and Phase 2 `build_schema()` schema tags before `align_concept()` can create a recovered project.
- Multi-dataset recovery now refuses ambiguous session state unless `dataset_id` is explicit, preventing the wrong dataset from being silently bound to Phase 3.
- Phase 3 and Phase 4 explicit confirmation state now survives MCP session reloads; unconfirmed artifacts remain blocked, while legacy locked-plan projects remain resumable.
- Legacy projects that store `plan_locked=true` remain locked after reload even when old `analysis_plan.yaml` files do not yet contain a `locked` field.
- `run_intake(project_id=...)` now rejects unknown project IDs instead of falling back to an unscoped session-only intake.
- VSIX chat tool policy now blocks partial RDE MCP tool lists missing `init_project`, and report/audit command filters keep the bootstrap chain visible.

### 0.4.10 Added

- Regression coverage for no-schema/no-intake recovery refusal, multi-dataset recovery ambiguity, confirmation reload gates, legacy locked-plan rehydrate compatibility, and partial MCP tool-list detection.

## [0.4.9] - 2026-05-07

### 0.4.9 Fixed

- `align_concept()` can now recover an auditable project context when `run_intake()` and `build_schema()` were run session-only because the client tool list omitted or cached out `init_project()`.
- Recovery writes Phase 0-2 artifacts, binds the active dataset, persists the project, and then continues through the normal Phase 3 confirmation gate instead of bypassing harness controls.

### 0.4.9 Added

- Live MCP tool-list regression coverage verifies the running server exposes `init_project`, `run_intake`, `build_schema`, and `align_concept`.
- VSIX command-filter regression coverage verifies `init_project` remains visible after command-level filtering.

## [0.4.8] - 2026-05-07

### 0.4.8 Fixed

- No-active-project errors now point agents to the canonical Phase 0 tool `init_project()` instead of stale `create_project()` guidance.
- VSIX `/pipeline` tool policy now exposes the full Phase 0-7 bootstrap chain before `align_concept()`, preventing project/intake/schema setup from being skipped.
- Local hook runtime state is now ignored so release commits do not capture workspace-specific hook telemetry.

### 0.4.8 Added

- Root Codex/Cline RDE scaffold assets generated by the VSIX workspace setup flow are now tracked with the repo harness.

## [0.4.7] - 2026-05-07

### 0.4.7 Added

- Phase 8 autoresearch durable runner tools for next-task execution, queue drain, status/progress artifacts, and resume-aware overnight exploration.
- No-code UX harness tools and VSIX dashboard for approval cards, harness status, artifact index, and blocker playbook.
- Branch/autoresearch control manifest coverage, VSIX allowlist updates, prompt sync, and docs/tool sync tests for 49 MCP tools.

### 0.4.7 Fixed

- Branch/autoresearch execution now requires a confirmed locked plan and successful readiness, preventing quick-explore bypass before Phase 8.
- Autoresearch lifecycle now handles empty queues, failure budgets, completed/failed resume blocking, expired lease reclaim, and lifecycle decision logging.
- Phase 4 agent docs now use the two-step draft/review/confirm contract.
- UX artifact index and dashboard previews now redact absolute local paths.

## [0.4.6] - 2026-05-06

### 0.4.6 Added

- Core product doctrine for non-data-scientist workflows, including explicit `core_goal:*` readiness gaps for data understanding, planning, reproducibility, execution/interpretation, report generation, no-code operation, and agent-friendly harness coverage.
- Local-lite advanced analysis fallback for VSIX/no-Docker usage: logistic regression, multiple regression/GLM, ROC/AUC, basic power analysis, Kaplan-Meier summaries, Cox regression when feasible, and lightweight propensity scoring.
- Product and agent documentation covering 13-phase granularity, subagent usage boundaries, hooks/workflows/instructions, multi-platform VSIX behavior, and optional automl-stat-mcp positioning.

### 0.4.6 Fixed

- `report_readiness`, `assemble_report`, `export_report`, `run_audit`, and `auto_improve` now treat missing core workflow artifacts as production-readiness blockers instead of relying only on publication bundle checks.
- VSIX automl status messaging now describes automl-stat-mcp as an optional heavy engine and no longer implies Docker is required for the core complete-report flow.
- Advanced-analysis output no longer prompts users to start Docker when a local-lite analysis completed successfully.

## [0.4.5] - 2026-05-06

### 0.4.5 Added

- Canonical 13-phase harness alignment across MCP runtime, agent-control manifest, prompts, AGENTS/SPEC docs, memory bank, and VSIX runtime instructions.
- VSIX workspace setup now scaffolds Copilot, Codex, and Cline assets, including root `AGENTS.md`, `.codex/skills`, and `.clinerules` rules/workflows.
- VSIX release checks now include asset sync validation and bundled-tool install smoke testing.
- Value-level PII detection now flags generic columns that contain email, phone, SSN-style, or national-ID-like sample values.

### 0.4.5 Fixed

- Phase 4/5/6 planning gates now produce distinct creative-ideation, plan-completeness-review, and locked-plan artifacts before readiness/execution.
- Report readiness now reads `analysis_plan_review.json` from Phase 5, matching the canonical 13-phase artifact contract.
- Project-bound datasets can now rehydrate from Phase 1 intake artifacts after MCP session reset.
- Phase 7 readiness now checks Phase 4/5 artifacts and includes Shapiro-Wilk normality previews for continuous variables.
- Decision and deviation log entries now identify Phase 8 execution rather than legacy Phase 6 execution.

## [0.4.4] - 2026-04-14

### 0.4.4 Fixed

- Loading a persisted project now repairs stale `status`, `completed_phases`, and `plan_locked` from existing phase artifacts before rehydrating the MCP session, so legacy projects can resume from their real artifact-backed progress instead of getting stuck at an older JSON phase.
- Older projects with complete Phase 7-10 artifacts can now be reopened and extended without cloning their artifacts into a separate follow-up project just to satisfy phase gates.

## [0.4.3] - 2026-04-14

### 0.4.3 Added

- Three new SVG architecture figures under `docs/figures/` covering the overall concept, DDD system architecture, and the then-current governed workflow.
- Visual Overview sections in both `README.md` and `README.zh-TW.md` so the new diagrams are visible directly from the repository landing pages.

### 0.4.3 Fixed

- Repository-wide formatting and small lint/type cleanup needed for the CI quality gate to pass consistently after the documentation update.
- The AKI report export helper now satisfies the repository Ruff import-order rule when executed directly.

## [0.4.2] - 2026-04-14

### 0.4.2 Fixed

- AKI helper scripts now resolve `data/` and `src/` paths from the repository root instead of the caller cwd, so direct script execution behaves consistently on macOS, Linux, and Windows.
- Local runtime outputs now stay out of Git status by ignoring short-ID `data/projects/*.json` metadata files and `uv.lock`.

## [0.4.1] - 2026-04-14

### 0.4.1 Fixed

- VS Code extension project creation now resolves `data/projects/` from `RDE_WORKSPACE` instead of the MCP server process cwd, so `init_project()` writes new project folders into the active workspace rather than the user's home directory.
- Persisted project metadata now rehydrates back into the MCP session after a server reset, including pipeline completion state and plan-lock status, so tools like `get_pipeline_status(project_id=...)` can continue from saved workspace projects.
- Pre-commit artifact gate resolution is now repository-root relative and its path matcher accepts both `/` and `\`, so the release harness behaves consistently on macOS, Linux, and Windows checkouts.

## [0.4.0] - 2026-03-30

### 0.4.0 Added

- **Autonomous EDA Planner** (`AutonomousEDAPlanner`): greedy candidate ranking, multi-round plan enrichment, deterministic methodology review/repair, execution schedule generation, and `statsmodels`-centered baseline analysis script generation.
- **`propose_analysis_plan()` MCP tool**: generates a pre-lock blueprint with ranked candidates, coverage tags, enrichment rounds, and a reviewable statsmodels script before plan registration.
- **`statsmodels>=0.14`** added as first-class local modeling dependency for OLS, logistic, GLM, ANOVA, and multiple-testing correction.
- **Vendor integration overhaul**: `AutomlGateway` now targets the real `automl-stat-mcp` submit-based contract (`/analysis/submit`, `/propensity/submit`, `/survival/submit`, `/roc/submit`, `/power/submit`, `/train/automl`), with proper job-ID polling and fallback.
- **Phase 6 `run_advanced_analysis()`** extended with `survival_analysis`, `roc_auc`, `power_analysis`, and `automl_training` parameter mappings for vendor delegation.
- **Timestamp-prefixed project folders**: `init_project()` now creates `data/projects/YYYYMMDD_HHMMSS_<project_id>/` for human-readable chronological sorting while keeping the stable 8-char `project_id`.
- **Vendor stats-service fix**: re-exported `StatisticalTestRequest` / `StatisticalTestResponse` in vendor `domain.ports` so the Docker container starts without `ImportError`.
- Integration test for timestamp-prefixed folder naming contract.
- Planner unit tests and benchmark suite covering grouped/binary, repeated-measure, and learning-curve scenarios.
- Live vendor integration tests exercising `AutomlGateway` against the real Docker stack (stats-service + automl-api + Redis).

### 0.4.0 Fixed

- `AutomlGateway` endpoint paths aligned to vendor's actual `/analysis/submit` contract (was using legacy `/analysis/direct`).
- `_textify` test helper now correctly handles MCP tuple return shape `([TextContent(...)], metadata)`.
- Nullable-project assertions added in `get_pipeline_status`, `get_decision_log`, `get_deviation_log`, `log_deviation` to prevent unhandled `None` dereferences.

## [0.3.0] - 2026-03-28

### 0.3.0 Fixed

- Local dev MCP startup now prefers `uv --project <workspace>` or a uv-managed workspace `.venv` over an arbitrary configured Python path, avoiding missing dependency errors such as `ModuleNotFoundError: No module named 'mcp'`.
- Phase 6 analysis execution now marks `EXECUTE_EXPLORATION` complete as soon as governed analysis work is logged, so `collect_results()` no longer fails on a false missing prerequisite.
- Phase 7 results collection now counts executed analyses from both analysis results and decision logs, preventing under-reported plan coverage in real-data runs.
- Phase 9 audit completeness no longer incorrectly treats Phase 9/10 outputs as missing prerequisites during the audit itself.
- Plan-adherence auto-detection now preserves advanced-analysis variables, preventing false deviation logs for planned `run_advanced_analysis()` executions such as learning-curve CUSUM.
- Windows/macOS CJK font fallback is now configured for matplotlib export, reducing missing-glyph warnings in clinical figures.

### 0.3.0 Added

- `generate_table_one()` now persists `table_one.md` and `table_one.json` as Phase 6 artifacts.
- Local `learning_curve_cusum` support was added to `run_advanced_analysis()`, including operator-level CUSUM summaries and persisted markdown/json artifacts.
- Phase 8 report assembly now includes optional `Table 1 — Baseline Characteristics` and `Sensitivity Analysis` sections when those artifacts are present.
- Phase 8 report assembly now includes an optional `Learning Curve CUSUM` section when advanced-analysis markdown artifacts are present.
- `export_handoff()` now packages Table 1, learning-curve CUSUM, and sensitivity-analysis artifacts for downstream paper-writing workflows.

## [0.2.1] - 2026-03-28

### Fixed

- VSX extension no longer depends on publishing `research-data-explorer` to a Python package registry; packaged builds now run a bundled local Python project, and repo workspaces continue to run the local source tree directly.
- VSX extension: `setupWorkspace()` and `loadSkillContent()` were copying/reading from non-existent `vscode-extension/{skills,agents,prompts}/` directories — these resources now ship bundled inside the extension.
- `run_repeated_measures` was registered in the VSX tool policy but missing from AGENTS.md tool inventory.
- H-003 soft-constraint description was ambiguous (`≥ 10` could be read as "reject when n >= 10").

### Added

- `vscode-extension/skills/` — 8 bundled skill directories (data-profiling, eda-workflow, git-precommit, memory-checkpoint, memory-updater, report-generator, session-end, session-start)
- `vscode-extension/agents/` — 9 bundled agent definition files
- `vscode-extension/prompts/` — 4 bundled prompt templates
- `vscode-extension/copilot-instructions.md` — VSX-specific Copilot instructions

## [0.1.0] - Pending

### Planned

- VS Code extension packaging, validation, and marketplace publish workflows.
- Auditable raw-data normalization and workflow consistency checks across repo and extension.
