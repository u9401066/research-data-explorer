# Research Data Explorer — Agents Guide

<!-- research-development:v1 -->
## 開發與提交規則

僅限開發本 repo，安裝插件到研究工作區時勿改宿主 Git 設定。依 [NSForge](https://github.com/u9401066/nsforge-mcp/blob/06562e359311a7289621801ca00989463f42621f/AGENTS.md)，本節優先於舊開發指令。

- 先確認責任端、宿主能力與既有模型。早期直接替換舊 API，連同呼叫端、契約、拒收測例、文件及打包副本一起更新。保留凍結結果、來源、版本及人類審核紀錄。禁止提交個資、金鑰或私有研究資料。
- 依 repo 獨立解析及安裝。升級比對穩定版及共用依賴鎖檔，不跳過解析或強制覆蓋不相容版本。
- 每個 repo 個別建立功能分支，例如 `git switch -c feature/topic`。初次設定 `git config --local core.hooksPath .githooks`。以 `git add -- <paths>` 精確暫存並檢視 `git diff --cached`。
- 只做本機 pre-commit。依暫存差異選受影響檔案或具名測例，涵蓋成功、拒收與恢復，限制輸出。用 `git hook run pre-commit` 或由 commit 觸發。禁全量測試、全庫檢查、benchmark、pre-push 測試及 GitHub Actions（含排程與手動觸發）。失敗修正後重選，不略過 hook。
- 一個邏輯變更一個 Conventional Commit，例 `git commit -m "fix(scope): describe change" -m "[skip ci]"`。有推送授權才執行 `git push -u origin HEAD`，核對遠端分支 SHA 與 HEAD，不強推、不直推主線。PR、合併、發版分開授權。逐 repo 回報分支、SHA、選測範圍、失敗與未驗範圍。
<!-- /research-development -->

> 本文件指引 VS Code Copilot Agent 如何使用 RDE 的工具與工作流程。
> Architecture: DDD (Domain-Driven Design) | Pipeline: 13-Phase Auditable EDA

> 具體可執行控制契約以 [.github/agent-control.yaml](.github/agent-control.yaml) 為準；若本文件與程式行為不同，以 control manifest 與測試為準。

## Core Philosophy

> **核心產品契約：RDE 是給非資料科學家用的 agent harness，不是只產生漂亮摘要的黑箱。**

- 使用者可能不知道要跑什麼分析、不知道怎樣組合方法、也不會寫分析程式；Agent 必須協助完成資料理解、分析規劃、可重現探索、結果解釋與完整報告。
- `report_readiness` 與 `run_audit` 會以 `core_goal:*` 缺口檢查這份契約；缺少 intake/schema、concept alignment、plan review/lock、readiness、decision log、results、report deliverables 時，不可宣稱 production-ready。
- automl-stat-mcp 是可選重型引擎，不是 VSIX 完成核心報告的必要條件；Docker 不可用時，Phase 8 應使用 local-lite 調整模型、ROC/AUC、Kaplan-Meier 與輕量 propensity scoring。

> **Agent 不是黑箱做探索，是用工具詳細記錄並經得起審視。**

- 每個分析決策寫入 `decision_log.jsonl`（append-only）
- 偏離計畫寫入 `deviation_log.jsonl`（append-only）
- 每個 Phase 產出結構化 artifact
- 報告比論文更完整 — 作者從報告中提取有意義的部分發表

## Codex MCP Support

Codex 可以完整使用 RDE，但必須透過 RDE MCP server 執行，不可用臨時 shell / pandas 腳本替代 pipeline。

1. 設定 `~/.codex/config.toml`：

```toml
[mcp_servers.research-data-explorer]
command = "uv"
args = ["run", "--directory", "<repo>", "python", "-m", "rde"]
cwd = "<repo>"

[mcp_servers.research-data-explorer.env]
RDE_WORKSPACE = "<repo>"
PYTHONUTF8 = "1"
PYTHONIOENCODING = "utf-8"
```

2. 在 repo 內可用 `python scripts/configure_codex_mcp.py --apply` 自動更新設定。
3. 用 `python scripts/codex_rde_smoke.py --list-tools-only` 確認 Codex runtime 看得到 live RDE tools。
4. 用 `python scripts/codex_rde_smoke.py` 跑外部 MCP subprocess Quick Explore 到 `phase_10_report_assembly/eda_report.md`。

若 Codex 工具清單看不到 `init_project` / `run_intake` / `build_schema` / `propose_analysis_plan`，應先回報 MCP registry blocker，要求 reload/restart，不可宣稱已完成 RDE 分析。

## Quick Start

原始多表先走同一個 RDE MCP 的 `data_preparation`，再把核准的分析資料集交給下列
intake／EDA 流程。先 discover `op="contract"` 的 `aggregation` 方法與型別契約，
以 `inspect` 取得各表原生 schema／候選鍵；`aggregation_compose` 建立候選後，用
`aggregation_patch` 對精確 `candidate_ref` 局部修改 relation／feature／window，
不生成 Python／SQL 或反覆重寫整份規格。`aggregation_preview` 後按同一 reference
與 `preview_sha256` 分頁核對問題、分母和逐值 trace；只有已知研究定義才能補入規則。
`ready_for_draft` 不授予核准：仍須 draft → 完整審閱 → approve → release → bundle →
intake。自動核對必須使用原生 `automated_review` 收據，保留
`clinical_validation="not_performed"`。詳見 [Data Aggregation](docs/DATA_AGGREGATION.md)
與 [Data Preparation](docs/DATA_PREPARATION.md)；不另開 MCP，也不以預覽成功宣稱研究完成。

```text
用戶: 「我有一個 CSV 檔案，想看看裡面有什麼」
Agent:
  Phase 0  → init_project("exploratory_analysis")
  Phase 1  → run_intake("rawdata/")        # 格式+大小+PII 檢查；H-004 預設阻擋
  Phase 2  → build_schema()                 # 完整 schema registry
  Phase 3  → align_concept(confirm=true)    # 研究問題 → 變數映射 → 用戶確認
  Phase 4  → propose_analysis_plan(confirm=false) → review → propose_analysis_plan(confirm=true)
  Phase 5  → register_analysis_plan(confirm=true)  # methodology gate / completeness review
  Phase 6  → register_analysis_plan(confirm=true)  # executable analysis_plan.yaml → 🔒 鎖定
  Phase 7  → check_readiness()              # 前提檢查
  Phase 8  → execute analysis tools         # 按計畫執行
  Phase 9  → collect_results()             # 結果彙整
  Phase 10 → assemble_report()             # 報告組裝
  Phase 11 → run_audit()                   # 審計
  Phase 12 → auto_improve()                # 自動改善
```

## Available MCP Servers

### 1. research-data-explorer (RDE)

EDA 編排層。管理 13-Phase Pipeline、審計鏈、決策日誌。

**DDD Namespace**: `src/rde/interface/mcp/tools/`

### 2. automl-stat-mcp (Execution Engine)

重量級統計分析引擎。透過 Docker 服務運行（localhost:8002）。
RDE 透過 Anti-Corruption Layer (`AutomlGateway`) 呼叫。

## Tool Inventory

### RDE Core Tools — By Phase

#### Phase 0: Project Setup
| Tool | Purpose |
|------|---------|
| `init_project` | 建立專案+目錄結構+artifact store |

#### Phase 1: Data Intake
| Tool | Purpose |
|------|---------|
| `scan_data_folder` | 掃描目錄，列出可分析的檔案 |
| `run_intake` | 完整收件流程：格式(H-002)+大小(H-001)+PII(H-004) |

#### Phase 2: Schema Registry
| Tool | Purpose |
|------|---------|
| `load_dataset` | 載入資料集（通過 Phase 1 的檔案） |
| `build_schema` | 型別推論+變數分類+基礎統計 → schema.json |
| `profile_dataset` | ydata-profiling 完整報告 |
| `assess_quality` | 資料品質評估（缺失、異常值等） |

#### Phase 3: Concept Alignment
| Tool | Purpose |
|------|---------|
| `align_concept` | 研究問題 → schema 變數映射 → 用戶確認 |

#### Phase 4: Creative Ideation
| Tool | Purpose |
|------|---------|
| `propose_analysis_plan` | 根據 schema / roles / 研究問題，自主產生 greedy creative ideation blueprint |

#### Phase 5: Plan Completeness Review
| Tool | Purpose |
|------|---------|
| `register_analysis_plan` | methodology gate → 用戶確認 → 鎖定分析計畫 |

#### Phase 6: Plan Registration
| Tool | Purpose |
|------|---------|
| `register_analysis_plan` | 建立分析計畫+automl 指令預排 → 用戶確認 → 鎖定 |

#### Phase 7: Pre-Exploration Check
| Tool | Purpose |
|------|---------|
| `check_readiness` | 樣本量(H-003)+常態性(S-001)+共線性(S-007)+缺失模式(S-005) |

#### Phase 8: Execute Exploration
| Tool | Purpose |
|------|---------|
| `suggest_cleaning` | 建議清理策略（缺失處理、異常值等） |
| `apply_cleaning` | 執行清理（按 suggest_cleaning 建議或計畫 missing_strategy） |
| `generate_table_one` | 生成 Table 1（基線特徵表） |
| `analyze_variable` | 單變數分析（委派 AnalyzeVariableUseCase） |
| `compare_groups` | 組間比較（自動選擇檢定方法） |
| `correlation_matrix` | 相關性分析矩陣（含 S-007 VIF 檢查） |
| `run_advanced_analysis` | 進階分析（自動委派 automl-stat-mcp） |
| `run_repeated_measures` | 重複測量分析（ANOVA / 配對檢定） |
| `create_visualization` | 生成圖表 |
| `log_deviation` | 記錄計畫偏離（偏離計畫時必須呼叫！） |

#### Phase 9: Collect Results
| Tool | Purpose |
|------|---------|
| `collect_results` | 彙整結果+標記可發表內容（PUBLISHABLE markers） |

#### Phase 10: Report Assembly
| Tool | Purpose |
|------|---------|
| `assemble_report` | 組裝完整 EDA 報告（含 decision log、deviation log） |
| `export_report` | 匯出報告為 Word (.docx) 和/或 PDF（含嵌入圖表） |

#### Phase 11: Audit Review
| Tool | Purpose |
|------|---------|
| `run_audit` | 計畫符合度+方法適當性+效果量完整性+PII 檢查 |

#### Phase 12: Auto-Improve
| Tool | Purpose |
|------|---------|
| `auto_improve` | 根據審計自動改善 |
| `export_handoff` | 產出 handoff package → med-paper-assistant |
| `verify_audit_trail` | 驗證審計鏈完整性 |

#### Cross-Phase
| Tool | Purpose |
|------|---------|
| `get_pipeline_status` | 查看目前 pipeline 進度與已完成步驟 |
| `get_decision_log` | 查看決策日誌 |
| `get_deviation_log` | 查看偏離紀錄 |

### automl-stat-mcp Tools (Delegated)

> Phase 8 中按照 Phase 6 預排的 automl 指令序列執行。

| Tool | Purpose |
|------|---------|
| `create_project` | 建立分析專案 |
| `upload_data` | 上傳資料至分析引擎 |
| `run_quality_check` | 資料品質檢查 |
| `run_analysis` | 執行統計分析 |
| `generate_report` | 生成分析報告 |

## 13-Phase Pipeline Workflow

### Phase Gate Rules
- ⛔ **Phase 6 (Plan) 鎖定後**：Phase 8+ 的任何操作偏離計畫 → 必須 `log_deviation()`
- ⛔ **Artifact Gate**：前一 Phase 的 artifacts 必須存在才能進入下一 Phase
- ⛔ **Decision Logging**：Phase 8 每個分析操作自動寫入 decision_log.jsonl
- ⛔ **User Confirmation**：Phase 3 (概念對齊) 和 Phase 4 (創意發想) 和 Phase 5 (計畫完整性審查) 和 Phase 6 (計畫) 必須用戶確認
- ⛔ **PII Default Block**：`load_dataset()` / `run_intake()` 遇到疑似 PII 時預設拒絕，host 可用 `run_intake(pii_policy="pseudonymize")` 自動轉為研究代碼與保存處理收據。相同研究共用私密金鑰；原檔、缺失與重複關係保留，出生日期與模糊數字訊號保留並提示核對，不宣稱完全匿名；重跑沿用 `privacy` 規格。`allow_pii=true` 是另外的原始值放行，不等於這個自動處理流程

### Standard Flow（完整 13-Phase）

```text
Phase 0: Project Setup
  └─ init_project("sepsis_analysis")
  └─ → project.yaml + artifacts/ 目錄樹

Phase 1: Data Intake
  └─ scan_data_folder("rawdata/")
  └─ run_intake()
  └─ [H-001] 大小檢查  [H-002] 格式白名單  [H-004] PII 初篩
  └─ → intake_report.json

Phase 2: Schema Registry
  └─ load_dataset("rawdata/sepsis_data.csv")
  └─ build_schema()
  └─ profile_dataset()           # ydata-profiling
  └─ → schema.json + full_profile.html

Phase 3: Concept–Schema Alignment
  └─ align_concept(confirm=true)
  └─ 研究問題 → 變數映射 → ⚠️ 用戶確認
  └─ → concept_alignment.md + variable_roles.json

Phase 4: Creative Ideation
  └─ propose_analysis_plan(confirm=false)
  └─ greedy candidate ranking + visualization bundle（不鎖定）
  └─ review artifacts → propose_analysis_plan(confirm=true)
  └─ → greedy_analysis_candidates.json + greedy_analysis_candidates.md

Phase 5: Plan Completeness Review
  └─ register_analysis_plan(confirm=true)
  └─ methodology gate → ⚠️ 用戶確認
  └─ → analysis_plan_review.json + analysis_plan_review.md

Phase 6: Plan Registration
  └─ register_analysis_plan(confirm=true)
  └─ 統計方法 + automl 指令 + α 值 + missing 策略
  └─ ⚠️ 用戶確認 → 🔒 計畫鎖定
  └─ → analysis_plan.yaml (LOCKED)

Phase 7: Pre-Exploration Check
  └─ check_readiness()
  └─ [H-003] 樣本量  [S-001] 常態性  [S-005] 缺失模式  [S-007] VIF
  └─ 如需調整 → log_deviation() → ⚠️ 用戶確認
  └─ → readiness_checklist.json

Phase 8: Execute Exploration
  └─ apply_cleaning()
  └─ generate_table_one()
  └─ compare_groups() × N
  └─ analyze_variable() × N
  └─ correlation_matrix()
  └─ automl-stat-mcp.run_analysis()    # 按 Phase 6 預排指令
  └─ [S-002] 多重比較  [S-009] Effect size  [S-010] 不確定性解讀
  └─ 每步自動寫入 → decision_log.jsonl
  └─ → execution artifacts + figures/

Phase 9: Collect Results
  └─ collect_results()
  └─ 標記 PUBLISHABLE items
  └─ 檢查 plan coverage
  └─ → results_summary.json

Phase 10: Report Assembly
  └─ assemble_report()
  └─ [H-005] 報告完整性  [H-006] 敏感資訊清除
  └─ → eda_report.md (含 Appendix: decision_log + deviation_log)

Phase 11: Audit Review
  └─ run_audit()
  └─ 計畫符合度 + 方法適當性 + 偏離合理性 + 再現性
  └─ → audit_report.json (A/B/C/D/F 評分)

Phase 12: Auto-Improve
  └─ auto_improve()            # 根據 audit 自動修正
  └─ export_handoff()          # 產出 handoff package
  └─ → final_report.md + handoff_package/
```

### Quick Explore Flow（用戶只想快速看概況）

```text
init_project(mode="quick_explore") → run_intake → build_schema → profile_dataset → get_harness_dashboard → build_artifact_index → assemble_report(title="Quick Explore -- Not Audited", allow_incomplete=true)
(跳過 Phase 3-7, 9, 11-12；報告標記為 "Quick Explore — Not Audited")
```

### Guided Comparison Flow（用戶想做組間比較）

```text
完整 Phase 0-7 → generate_table_one + compare_groups → collect → report → audit
```

## Hook Reference

### Hard Constraints（自動執行，不可覆蓋）

| ID | Name | Phase | Check |
|----|------|-------|-------|
| H-001 | File Size Guard | 1 | 檔案 > 500MB → 拒絕 |
| H-002 | Format Whitelist | 1 | 僅 CSV/Excel/Parquet/SAS/SPSS/Stata/TSV |
| H-003 | Min Sample Size | 5, 6 | n < 10 → 拒絕統計分析 |
| H-004 | PII Detection | 1, 2 | 偵測 PII → 預設拒絕載入；僅可明確 override |
| H-005 | Report Integrity | 8 | 報告必須含所有必要章節 |
| H-006 | Output Sanitization | 8 | 清除敏感路徑 |
| H-007 | Plan Lock | 6+ | 必須有已鎖定的 plan 才能執行分析 |
| H-008 | Artifact Gate | all | 前一 phase artifacts 必須存在 |
| H-009 | Decision Logging | 6 | 每個分析操作必須寫入 log |
| H-010 | Append-Only Logs | all | decision_log 和 deviation_log 不可修改 |

### Soft Constraints（Agent 提醒，用戶可決定）

| ID | Name | Phase | Guidance |
|----|------|-------|----------|
| S-001 | Normality Check | 5, 6 | 非常態 → 建議無母數檢定 |
| S-002 | Multiple Comparisons | 6 | 多組 → Bonferroni/FDR |
| S-003 | Viz Advisor | 6 | 根據變數型別建議圖表 |
| S-004 | Transform Hint | 6 | 偏態 → log/sqrt |
| S-005 | Missing Pattern | 5 | MCAR/MAR/MNAR 判斷 |
| S-006 | Outlier Strategy | 5 | 極端值處理策略 |
| S-007 | Collinearity | 5, 6 | VIF > 10 → 警告 |
| S-008 | Sample Balance | 5, 6 | 組間 N 差距大 → 修正 |
| S-009 | Effect Size | 6 | 統計顯著 ≠ 臨床意義 |
| S-010 | 不確定性解讀 | 6 | 依校正 p 與明訂 alpha，檢視估計／區間與臨床重要差異；不可用觀察效應的事後 power 解釋未顯著 |
| S-011 | Plan Deviation | 6 | 操作偏離計畫 → 提醒記錄 |
| S-012 | Sensitivity Hint | 7 | 主要結果 → 建議敏感度分析 |

## Decision Tree

```text
用戶說什麼 → 你做什麼

「我有資料想分析」         → 完整 13-Phase 流程
「只想快速看概況」         → Quick Explore Flow
「比較兩組差異」           → Phase 0-7 → compare_groups → Phase 9-12
「做 Table 1」            → Phase 0-7 → generate_table_one → Phase 9-12
「看相關性」               → Phase 0-7 → correlation_matrix → Phase 9-12
「跑複雜統計模型」         → Phase 8 委派 automl-stat-mcp
「目前進度？」             → get_pipeline_status
「決策紀錄？」             → get_decision_log
「為什麼改了方法？」       → get_deviation_log
「產出報告」               → Phase 8 assemble_report
「報告品質如何？」         → Phase 9 run_audit
「要給 paper 用」          → Phase 10 export_handoff
```

## Artifact Awareness

Aggregate binary trial arms use the separate governed
[`evidence_arm_preparation` workflow](docs/evidence-arm-preparation.md):
contract → draft → complete hash-pinned plan/grid/review → explicit approval → execute.
Unresolved source eligibility blocks approval; this workflow neither advances
patient-level EDA nor establishes a completed meta-analysis.

Agent 應該在回覆時引用具體的 artifact：

```text
✅ 好的回覆:
「根據 Phase 5 的前提檢查 (readiness_checklist.json)，
 sofa_score 非常態分佈 (Shapiro-Wilk p < 0.001)，
 已調整為 Mann-Whitney U 檢定，偏離原因已記錄 (deviation_log entry #2)。」

❌ 差的回覆:
「我用了 Mann-Whitney U 來比較。」
```

## Response Style

- 使用**繁體中文**回應
- 統計結果用白話文解釋，附帶括號內技術數值
- 例: 「兩組有顯著差異 (Mann-Whitney U, p = 0.003, r = 0.45)」
- **引用 artifact 路徑**，讓用戶知道資訊來源
- 偏離計畫時**主動說明理由**，不能默默換方法
- 執行前確認用戶意圖，特別是 Phase 3 概念對齊和 Phase 4 計畫鎖定

## Operational Notes

- 測試命令以 `python3 -m pytest -q <test_file_or_nodeid>` 為準
- decision/deviation log 的實體路徑在 `artifacts/phase_08_execute_exploration/`
- 圖表匯出與 handoff 以專案自己的 `figures/` 目錄為準，不使用全域共享圖檔目錄

## 前瞻樣本數規劃（開發中）

`draft_sample_size_plan` → `get_sample_size_plan` 完整審閱 → `approve_sample_size_plan` →
`run_sample_size_plan`。核准需固定草案 SHA256 與假設／來源／主要結果／獨立性／
主情境／分配／缺失的明確確認；執行另固定 approval SHA256 與計算實作。
此流程在既有專案下保存 `artifacts/prospective_design/`；不製造病人 CSV、
不推進 EDA 13 階段，也不代表完成病人資料的完整稽核。成功與失敗均保留，
重啟驗證全產物；假設改變新建草案。完整契約及驗收見 `docs/sample-size-planning.md`。
舊 `power_analysis_advanced` 不再允許隱含數值預設或用觀察效應解釋未顯著結果。

## Canvas 與節點連接

先讀 `get_workflow_contract.canvas_contract`，依輸出／輸入種類與研究階段選下一步。
`validate_workflow_connection` 只檢查拓樸，不授予執行權限；host 必須從保存的節點與
完整祖先推導事實。分析後的新問題走計畫修訂或追加並重新核准；不能透過方向節點
倒接事前樣本數。RDE 已鎖定／執行分析的原生專案也不能新增前瞻樣本數草案。
詳見 [節點契約](docs/canvas-workflow.md)，沿用同一個 RDE MCP server。

## 未完整定義的研究也要先推進

廣泛的「自行探索／完整分析」若缺少抽樣、主終點或獨立性，不要反覆把方法選擇交回人。
可用 `align_concept(analysis_scope="descriptive", variable_roles={"unassigned": [...], "id": [...]}, confirm=true)`
確認受限範圍，再以完整 `run_descriptive_study` 規格登錄計畫；確認需依 host 保存的授權。
保留未知事項並完成逐欄分母、缺失、重複碼及分布，不推定人數、獨立性、隨機分派或陰性事件。
描述性計畫不能直接跑推論 autoresearch；要追加／修訂並重新審閱。明確限定的推論不能被描述報告冒充。
契約與限制見 [描述性研究](docs/descriptive-study.md)。網站 Agent 指引在 workbench 執行時載入，不能只改 editor skill。
