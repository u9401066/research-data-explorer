# Research Data Explorer

RDE 是 MCP server + agent harness，協助 agent 與研究者在不必大量自行寫分析程式的情況下，完成具臨床意義、可重現、可追溯的科研報告。Agent 可以自由發展假設、質疑方法與提出敏感度分析；工具負責可信的執行與證據保存，研究者負責確認研究設計與解釋。

正式網站：<https://u9401066.github.io/research-data-explorer/>

英文入口請見 [README.md](README.md)。

![從研究設計、個案帳本、效果量與不確定性，到可審查結論](docs/assets/evidence-chain.svg)

## 0.6.0：具型別的臨床研究與因果流程

同一個 RDE MCP 新增五個有明確界線的原生家族：[PMM 多重插補](docs/imputation-study.md)、[二元分層 CMH／MH OR](docs/stratified-study.md)、[獨立連續終點 Welch 非劣性](docs/noninferiority-study.md)、[固定 1:1 傾向分數配對](docs/matching-study.md)，以及[基線目標試驗契約](docs/target-trial-source-validation.md)。目前有 **25 個能力家族、80 個工具、17 組 modules**；Agent 先讀 live catalog 與完整 schema，核對來源／規格，再將相同規格提案、核准、鎖定及執行。

每個流程保存人口帳本、凍結數值、表圖與來源證據，重用及重繪不得默默改方法或重新估計。配對目標限保留的 matched-treated 族群，推論為 pair-cluster 近似；TTE 限核准資料準備、單一基線處置及完整固定追蹤。不能把這些名稱擴稱成完整 ATT、動態策略 TTE、臨床有效性認證或論文重現。實際工程驗證與未測範圍見 [0.6.0 驗證紀錄](docs/release-0.6.0-validation.md)；Workbench／Qwen 驗收另行追蹤，正式發布以 [GitHub Releases](https://github.com/u9401066/research-data-explorer/releases) 為準。

## 依研究問題查找能力

先讀 [分析能力目錄](docs/analysis-catalog.md)，或呼叫 `get_analysis_catalog()`：六大類、25 項研究／流程能力，列出資料需求、產出、限制及真正派送入口。無需先上傳資料。指定 `family` 與 `detail=true` 取得完整結構規格；核准、來源與方法語意仍由原生驗證檢查。

外部證據合成／基因分析由對應執行器計算，RDE 接收並核對結果收據；optional AutoML 需另有可用 vendor。目錄不是環境健康檢查，不能因為能描述方法就宣稱可執行。

平台將這份目錄呈現為 SVG／PNG 能力圖及可搜尋清單。CLEF 只協助選大類；Agent 仍需讀取所選方法契約、核對研究事實與來源，才可在授權範圍執行。

## 多表資料準備與原生聚合（沿用 0.5.4 起的原生契約）

原始多表先走 [Data Preparation](docs/DATA_PREPARATION.md)，確認分析單位、關聯、族群與時間窗，再發布可追溯的分析資料集。[Data Aggregation](docs/DATA_AGGREGATION.md) 在同一個 `data_preparation` MCP 內提供十種原生方法、不可變候選版本、typed compose／局部 patch／read／preview／diff，以及逐步分母和逐值來源。Agent 先讀實際 schema 與方法契約，再修正被診斷定位的規則，不需要自行寫聚合程式或反覆重造整份規格。

預覽成功只表示可進入草案流程；仍須審閱、核准、發布與 prepared intake。自動技術核對保留 `clinical_validation="not_performed"`，不代表人工／臨床驗證或完整研究完成。軟體發布狀態與精確版本標籤另見 GitHub Releases。

## 臨床研究能力與可信度

- 既有本機方法 adapter 包含：風險比／勝算比／風險差、診斷準確度、exact McNemar、Bland–Altman、Cohen's kappa、GEE、隨機截距混合模型。各方法的參數、信賴區間與適用限制見[臨床方法文件](docs/clinical-methods.md)。
- 長格式配對比較必須以受試者 ID 對齊，不依資料列順序配對；每項 outcome 保存分析個案及排除數。重複測量明確區分共同完整樣本與各 contrast 的 pairwise-complete 樣本。
- 分析完整性逐一核對鎖定計畫中的必要項目與成功產物；重複執行、失敗或僅記錄想法不會灌高完成度。
- Autoresearch 接受 agent 自訂 `agent_proposals`；探索支線保留獨立證據，未支援的方法記為 `recorded` 而不是假裝執行。沒有顯著差異不代表研究失敗，p 值也不是研究品質分數。[設計與參考 repo](docs/autoresearch-design.md)。
- 使用官方 [MCP SDK v2](docs/mcp-v2.md)，提供結構化結果、工具效果／gate 宣告、workflow resources 與 prompts。[歷史 51 個工具的逐項檢查](docs/tool-review.md)列明驗證範圍。

```mermaid
flowchart LR
  A[研究問題與分析設計] --> B[受試者對齊與缺失處理]
  B --> C[每項結果的 case ledger]
  C --> D[效果量與不確定性]
  D --> E[計畫覆蓋率與限制]
  E --> F[研究者審查結論]
```

Audit 通過僅代表已實作的流程檢查通過，不保證研究設計無偏誤、臨床有效或論文可被接受。

## i18n / 文件同步

- 英文總覽：[README.md](README.md)
- 繁體中文總覽：[README.zh-TW.md](README.zh-TW.md)
- Agent 操作契約：[AGENTS.md](AGENTS.md)
- VS Code Extension 說明：[vscode-extension/README.md](vscode-extension/README.md)

當 governance、phase 編號、release 驗證證據、no-Docker 行為或 Codex/VSIX 啟動方式改變時，請同步更新以上文件、[CHANGELOG.md](CHANGELOG.md) 與 `memory-bank/`。

## 歷史版本驗證紀錄

歷史 0.5.3 完整 Python 核心回歸：1,153 passed、76 skipped、5 optional vendor tests deselected；extension 40 tests 通過。該輪能力宣告與派送驗證不代表重新臨床驗證每個方法；歷史 0.5.4 為 1,311 passed、76 skipped、5 optional vendor deselected 與 40 項 extension tests；本版驗證見頁首。

歷史 0.5.0 本機驗證：411 項 Python 測試通過（6 項明確跳過）、40 項 extension
測試通過、50 個 MCP tools 契約檢查通過、桌面／手機 Chromium QA 通過。
wheel、source archive 與 VSIX 已核對程式和圖片內容。最終遠端發布證據見
[release workboard](docs/release-0.5.0-plan.md)。

這份 README 與網站目前對齊下列實作，而不是只沿用舊文件描述：

| 合約面向 | 程式碼來源 | 目前事實 |
| --- | --- | --- |
| Public workflow | [src/rde/application/pipeline/__init__.py](src/rde/application/pipeline/__init__.py) | `PipelinePhase` 定義 13 個 phase，從 `phase_00_project_setup` 到 `phase_12_auto_improve` |
| MCP server registration | [src/rde/interface/mcp/server.py](src/rde/interface/mcp/server.py) | 官方 SDK v2 `MCPServer` 註冊 17 組 tool modules |
| MCP tool surface | [src/rde/interface/mcp/tools](src/rde/interface/mcp/tools) 與 [vscode-extension/package.json](vscode-extension/package.json) | 80 個 expected MCP tools，與即時 SDK registry 及工具契約一致 |
| Agent control contract | [.github/agent-control.yaml](.github/agent-control.yaml) | phase controls、override flags、audit paths、delegation、UX harness、core goal contract |
| VSIX harness | [vscode-extension/src/extension.ts](vscode-extension/src/extension.ts) 與 [vscode-extension/package.json](vscode-extension/package.json) | MCP provider、`@rde` chat participant、Command Palette 指令、Codex config helper、optional automl check |
| Report readiness | [src/rde/interface/mcp/tools/report_tools.py](src/rde/interface/mcp/tools/report_tools.py) | `minimum_complete`、`academic_ready`、`production_ready`、publication bundle、semantic quality、claim provenance、core-goal audit |

## 核心產品契約

RDE 是給非資料科學家使用的 agent harness，不是只產生漂亮摘要的黑箱。目標使用者可能有真實資料，但不知道該跑哪些分析、不知道怎樣組合方法，也不會寫分析程式。因此 MCP + harness 必須讓 agent 完成：

1. 了解資料：intake、schema、profile、quality、PII 檢查。
2. 規劃分析：從研究問題與變數角色產生可審查的分析計畫。
3. 可重現探索：每個決策與偏離都寫入 append-only log。
4. 完成分析並嘗試解釋：Docker 不可用時仍可用 local-lite 跑核心報告路徑。
5. 產出報告：包含 artifact、audit、handoff 與可追溯脈絡。

`report_readiness` 與 `run_audit` 會正式檢查這份契約。缺少資料理解、分析規劃、readiness、執行解釋、可重現紀錄、報告產出或 agent/no-code harness 時，會以 `core_goal:*` 缺口阻擋 `production_ready`。

## MCP + Harness 設計

0.7.8 實驗候選版會在下一次修稿時顯示前稿未選引用的原文位置、本輪可選的卡、剩餘名額及未改句用到的既有選卡。駐站模型自行決定換卡或修訂論述，來源與數值仍逐項核對。[段落組稿契約](docs/analysis-catalog.md#resident-descriptive-manuscripts)

0.7.7 實驗候選版逐動作定位抽樣限制的謂詞、受詞與原文。若作者宣稱樣本具有母群代表性，仍需提出適切的抽樣依據。

0.7.6 實驗候選版會把具名分組欄位、組碼清單及宣告的組數連回原始分組觀測。每次審稿留下作者原句、字元位置及來源雜湊。同段的平均值、百分比等數字仍須個別引用。

0.7.5 實驗候選版的 `resident_exploration` 可讓駐站模型自行撰寫、修訂二十個研究段落。逐句修訂依保留內容計算句數，防止刪去最後兩句之一；句數不足時由作者在指定句位補寫。審稿會將單一欄位代碼前具名的統計量與原生欄位比對。六項原生探索保留實際運算結果，數值引用退件時，模型可查閱各候選卡未通過的條件。成稿另附讀者證據索引，可查核數值、單位、欄位、原生定位與雜湊。Workbench 封存模型對話及獨立科學評閱結果。[段落組稿契約](docs/analysis-catalog.md#resident-descriptive-manuscripts) · [逐動作評閱與原稿](https://github.com/u9401066/research-workbench/tree/work/bonsai-reviewed-research-20261126/studies/2026-11-26-medical-exploration/resident)

目前 RDE 提供 80 個 MCP tools，分布於 17 組 modules：

| Module | 數量 | 工具 |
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

`run_repeated_measures` 對兩時點資料使用依原始列對齊的 Wilcoxon signed-rank；三個以上時點使用共同完整個案的 Friedman 主檢定。Post-hoc 可選固定 complete cohort 或每個 contrast 各自的 pairwise-complete rows，並逐一記錄各時點可觀察數、實際配對 n、排除數與 case strategy。Paired 圖註記使用相同的 tie-aware SciPy 方法；報告重建時，每組變數只採最新 durable result，同一實體圖路徑只保留一筆 manifest。

UX harness 是給 no-code 使用者與 agent 看見流程狀態的控制面：

- `get_approval_card` 產生下一個需要確認的 tool call、目的與應檢查 artifacts。
- `get_harness_dashboard` 回報 project、progress、next suggested phase、plan lock、pending approval 與 artifact count。
- `build_artifact_index` 建立 project-scoped artifact index，方便報告與 handoff 追蹤來源。
- `get_blocker_playbook` 在 prerequisite、confirmation、artifact 或 readiness gate 阻擋時，給出可執行下一步。

這些 UX tools 只做導覽與 artifact 產出；不執行統計、不覆蓋 PII gate、不跳過確認、不繞過 locked plan。

## RDE 解決什麼問題

傳統 EDA 很難審查，因為方法變更常常沒有記錄，中間決策散落在 notebook 或口頭說明裡，最後報告也不一定能重現。RDE 的價值不是「跑最多方法」，而是把較窄但可信的分析方法池放進一個可治理、可審計、可交接的流程。

RDE 會強制：

- 先建立 project，再收資料。
- 先完成 intake / schema，再做概念對齊。
- Phase 3 / Phase 4 / Phase 5 / Phase 6 需要明確確認。
- Phase 6 鎖定分析計畫後，Phase 8 若偏離計畫必須記錄 deviation。
- 每個 phase 都產出結構化 artifact。
- decision log 與 deviation log 必須 append-only。

## 視覺總覽

### 整體概念

![整體概念](docs/figures/01-overall-concept.svg)

### DDD 系統架構

![DDD 系統架構](docs/figures/02-system-architecture.svg)

### 13-Phase Workflow

![13-Phase Workflow](docs/figures/03-workflow-detail.svg)

## 13-Phase 受治理流程

1. Phase 0: `init_project`
2. Phase 1: `run_intake`
3. Phase 2: `build_schema`、`profile_dataset`
4. Phase 3: `align_concept(confirm=true)`
5. Phase 4: `propose_analysis_plan(confirm=false)` 先產生 draft，review 後用 `confirm=true` 確認
6. Phase 5+6: `register_analysis_plan(confirm=true)` 做 methodology review 並鎖定 Phase 6 plan
7. Phase 7: `check_readiness`
8. Phase 8: `compare_groups`、`correlation_matrix`、`generate_table_one`、`run_advanced_analysis`、`create_visualization` 等分析工具
9. Phase 9: `collect_results`
10. Phase 10: `assemble_report`
11. Phase 11: `run_audit`
12. Phase 12: `auto_improve`、`export_handoff`、`verify_audit_trail`

## Hard Constraints

- H-001: 檔案大小限制。
- H-002: 格式白名單。
- H-003: 最小樣本數。
- H-004: PII 預設阻擋，僅能明確 override。
- H-005: 報告完整性。
- H-006: 輸出敏感資訊清理。
- H-007: Phase 8 執行需要 Phase 6 locked plan。
- H-008: Artifact gate。
- H-009: Decision logging。
- H-010: Append-only logs。

Soft constraints 包含常態性、多重比較、缺失模式、共線性、effect size、power analysis 與敏感度分析提醒。

## no-Docker local-lite 路徑

`automl-stat-mcp` 是可選重型引擎，不是 VSIX / Codex 完成核心報告的必要條件。Docker 不可用時，RDE 仍會用 local-lite 支援核心報告路徑：

- 描述統計與 Table 1。
- 組間比較。
- ROC/AUC、基本 power hint。
- Kaplan-Meier 摘要。
- 輕量 propensity scoring。
- 高維 logistic / linear model 的 numpy fallback。
- 常見 Matplotlib 圖表輸出。

特殊研究設計、非常領域化的統計方法或超出目前 delegator/vendor contract 的分析，仍需要客製 integration 或人工方法學審核。RDE 會透過 readiness/audit/blocker artifact 說明缺口，而不是假裝完成。

## Codex / VSIX 支援

Codex 可以透過 RDE MCP server 使用完整工具鏈，不應用臨時 shell / pandas 腳本替代 pipeline。建議使用：

```bash
python scripts/configure_codex_mcp.py --apply
python scripts/codex_rde_smoke.py --list-tools-only
python scripts/codex_rde_smoke.py
```

VSIX 啟動時會嘗試自動 upsert `~/.codex/config.toml` 的 `research-data-explorer` MCP block，也可以用 Command Palette 的 `RDE: Configure Codex MCP` 手動重跑。

## 目前驗證狀態

0.4.14 release 前已驗證：

- Python focused contract / harness tests。
- VSIX helper tests 與 TypeScript compile。
- MCP live tool inventory smoke：可看到 49 個 RDE tools，包含 `init_project`、`run_intake`、`build_schema`、`propose_analysis_plan`、`run_audit`。
- Quick Explore MCP smoke：可從外部 stdio subprocess 產出 Phase 10 report。
- 真實 Excel governed `--full-yolo` smoke：從 intake/schema/plan/readiness/Phase 8 execution/collect/report/audit/auto-improve 跑到 `production_ready`。
- Cross-platform entrypoint checks：VSIX helper tests 覆蓋 Codex MCP config upsert、UTF-8 env、Node `path`、workspace/project path 產生，以及 MCP subprocess 的 PATH/HOME/TEMP 等平台 runtime env；JSON/JSONL artifacts 也會 ASCII escape，避免 Windows ANSI/CP950 讀取 audit JSON 時破壞內容。
- GitHub Actions 已加入 Ubuntu / Windows / macOS Intel / macOS Apple Silicon VSIX smoke matrix，release 發布前會跑 helper tests、bundled Python install-shape smoke、package 與 package validation。
- Multi-workbook / multi-sheet governed rerun：兩個 Excel workbook、19 個 worksheet 已完成 sheet-scope alignment，產生 50 rows x 118 columns derived master；Phase 8 跑出 43 個分析、27 張圖、Table 1、多變量模型與 propensity/balance diagnostics；audit grade A，165/165，`report_readiness=production_ready`，且具 structured figure interpretation harness。

真實 Excel full-yolo 驗證摘要：

```text
audit grade: A
audit score: 130 / 130
report_readiness: production_ready
core_goal_audit: 9 / 9
publication bundle: met
decision log: 23 entries
plan adherence: 100%
```

驗證 artifact 範例：

- `.tmp/codex-full-yolo-final15/data/projects/20260508_124523_codex-rde-full-yolo_bf7434f6/artifacts/phase_10_report_assembly/eda_report.md`
- `.tmp/codex-full-yolo-final15/data/projects/20260508_124523_codex-rde-full-yolo_bf7434f6/artifacts/phase_11_audit_review/audit_report.json`

## 已知限制

1. Docker 與 `automl-stat-mcp` 是可選重型引擎；核心 no-Docker 報告路徑使用 local-lite。
2. 某些 vendor payload 在特定資料集上仍可能因 endpoint contract 回 422，RDE 會保留 fallback artifact。
3. 特殊分析如果超出目前 schema、delegator 或 vendor contract，需要客製整合，不應承諾為通用內建工具。
4. 本機可驗證 Windows 路徑與 VSIX/Codex helper；Linux/macOS Intel/Apple Silicon 的實機證據由 GitHub Actions VSIX smoke matrix 提供。

## Repository Layout

```text
src/rde/                         核心應用與 MCP tools
tests/                           regression / contract tests
vendor/automl-stat-mcp/          可選重型分析引擎
data/projects/                   每次分析的 project artifacts
                                新資料夾格式: YYYYMMDD_HHMMSS_<project_name_slug>_<project_id>
memory-bank/                     專案記憶與 release context
vscode-extension/                VS Code extension 與 packaged VSIX 支援
```

## 開發與驗證

```bash
python -m pytest -q
python scripts/codex_rde_smoke.py --list-tools-only
python scripts/codex_rde_smoke.py
cd vscode-extension
npm test -- extensionHelpers.test.ts
npm run compile
```

若修改 workflow governance，請同步更新：

1. [SPEC.md](SPEC.md)
2. [CONSTITUTION.md](CONSTITUTION.md)
3. [AGENTS.md](AGENTS.md)
4. [.github/copilot-instructions.md](.github/copilot-instructions.md)
5. [README.md](README.md)
6. [README.zh-TW.md](README.zh-TW.md)
7. [vscode-extension/README.md](vscode-extension/README.md)
8. [CHANGELOG.md](CHANGELOG.md)
9. `memory-bank/`
