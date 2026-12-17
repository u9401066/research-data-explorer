# Git Workflow Bylaw

> Version: 1.0.0 | 依據：CONSTITUTION.md Article II §1

## §1 分支策略

| 分支 | 用途 | 保護 |
| ---- | ---- | ---- |
| `main` | 穩定版本 | 禁止直接 push |
| `develop` | 開發整合 | PR review |
| `feature/*` | 功能開發 | 無 |
| `fix/*` | Bug 修復 | 無 |

## §2 Commit 規範

使用 Conventional Commits 格式：

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

### Type 列表

| Type | 用途 |
| ---- | ---- |
| `feat` | 新功能 |
| `fix` | Bug 修復 |
| `refactor` | 重構（不改行為） |
| `docs` | 文件更新 |
| `test` | 測試 |
| `chore` | 構建/工具 |
| `pipeline` | Pipeline 流程變更 |
| `hook` | Hook/Constraint 變更 |

### Scope 列表

| Scope | 對應 |
| ---- | ---- |
| `domain` | Domain layer |
| `app` | Application layer |
| `infra` | Infrastructure layer |
| `mcp` | MCP tools |
| `automl` | automl-stat-mcp 整合 |
| `phase-N` | Pipeline Phase N |

### 範例

```
feat(mcp): add propensity score delegation to automl

Pipeline Phase 6 now delegates propensity score matching to
automl-stat-mcp when service is available, with ScipyEngine
fallback.

Closes #42
```

## §3 Pre-commit Hooks

依根目錄 AGENTS.md「開發與提交規則」設定 `git config --local core.hooksPath .githooks`。先暫存，選測後執行 `git hook run pre-commit`。 保留 H-010、H-004/H-006、H-008 與報告清除檢查。

## §4 Data 檔案

### 不得 commit 的內容

- 原始資料檔案（`data/rawdata/` 在 `.gitignore`）
- 含 PII 的任何檔案
- 大於 50MB 的檔案

### 允許 commit 的內容

- `data/projects/*/project.yaml`
- `data/projects/*/artifacts/` (不含原始資料)
- `data/projects/*/decision_log.jsonl`
- `data/projects/*/deviation_log.jsonl`
- 報告輸出（經 H-006 清除後）
