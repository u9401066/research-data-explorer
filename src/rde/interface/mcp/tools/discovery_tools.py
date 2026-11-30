"""Discovery Tools — Phase 1 (Data Intake) & Phase 2 (Schema).

Includes orchestrated `run_intake` and `build_schema` tools.
All tools return markdown strings.
"""

from __future__ import annotations

from typing import Any
from rde.interface.mcp.tools._shared.numeric_summary import finite_stat


def _source_identity(path, sheet_name):
    import hashlib
    import os

    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        size = os.fstat(stream.fileno()).st_size
    return {"sha256": digest, "bytes": size, "filename": path.name, "sheet_name": sheet_name}


def _pii_gate_message(
    pii_vars: list[str], *, allow_pii: bool, context: str
) -> tuple[bool, str, str, str]:
    """Return a standardized H-004 decision for discovery/load flows."""
    if not pii_vars:
        return True, "", "", ""
    if allow_pii:
        return (
            True,
            "",
            "",
            (
                f"\n⚠️ **[H-004] 疑似 PII{context}: {', '.join(pii_vars)}\n"
                f"已依 allow_pii=true 明確允許載入，請盡快遮蔽或移除。\n"
            ),
        )
    return (
        False,
        "[H-004] 偵測到疑似 PII 欄位，已停止載入。",
        f"疑似欄位{context}: {', '.join(pii_vars)}",
        "先匿名化資料，或在明確知情下以 allow_pii=true 重新呼叫。",
    )


def _record_pii_release(
    project: Any,
    *,
    tool: str,
    source: dict[str, Any],
    columns: list[str],
    reason: str | None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Record an H-004 release, or explain why the data must not be loaded."""
    from rde.application.session import get_session

    if not reason or not reason.strip():
        return None, "使用 allow_pii=true 放行時，必須在 pii_release_reason 說明理由。"
    if project is None:
        return None, "放行疑似 PII 必須留下稽核紀錄，請先用 init_project() 建立專案。"
    try:
        entry = (
            get_session()
            .get_logger(project.id)
            .log_pii_release(tool=tool, source=source, columns=columns, reason=reason.strip())
        )
    except (OSError, ValueError) as error:
        return None, f"無法保存可信的放行紀錄：{error}"
    return entry, None


def _build_raw_data_coverage(
    *,
    loadable_files: list[Any],
    loaded_file_name: str,
    normalization: dict[str, Any],
) -> dict[str, Any]:
    """Summarize whether Phase 1 covered all raw workbooks and sheets."""
    loadable_entries: list[dict[str, Any]] = []
    for item in loadable_files:
        name = str(getattr(item, "file_name", ""))
        loadable_entries.append(
            {
                "file_name": name,
                "file_path": str(getattr(item, "file_path", "")),
                "file_format": str(getattr(item, "file_format", "")),
                "file_size_bytes": int(getattr(item, "file_size_bytes", 0) or 0),
                "loaded": name == loaded_file_name,
            }
        )

    unloaded_files = [
        item["file_name"] for item in loadable_entries if not bool(item.get("loaded"))
    ]
    sheet_assessments = normalization.get("sheet_assessments") or []
    unselected_candidate_sheets = [
        {
            "file_name": loaded_file_name,
            "sheet_name": str(item.get("sheet_name", "")),
            "classification": str(item.get("classification", "")),
            "score": item.get("score"),
            "row_count": item.get("row_count"),
            "column_count": item.get("column_count"),
            "reasons": item.get("reasons") or [],
        }
        for item in sheet_assessments
        if isinstance(item, dict)
        and str(item.get("classification", "")) == "data_candidate"
        and not bool(item.get("selected"))
    ]
    selected_sheets = [
        {
            "file_name": loaded_file_name,
            "sheet_name": str(item.get("sheet_name", "")),
            "classification": str(item.get("classification", "")),
            "score": item.get("score"),
            "row_count": item.get("row_count"),
            "column_count": item.get("column_count"),
        }
        for item in sheet_assessments
        if isinstance(item, dict) and bool(item.get("selected"))
    ]
    if normalization.get("selected_sheet_name") and not selected_sheets:
        selected_sheets.append(
            {
                "file_name": loaded_file_name,
                "sheet_name": str(normalization.get("selected_sheet_name")),
                "classification": "selected",
                "score": None,
                "row_count": None,
                "column_count": None,
            }
        )

    requires_review = bool(unloaded_files or unselected_candidate_sheets)
    recommendations: list[str] = []
    if unloaded_files:
        recommendations.append(
            "Load or explicitly exclude every loadable raw file before claiming whole-dataset coverage."
        )
    if unselected_candidate_sheets:
        recommendations.append(
            "Review unselected Excel sheets classified as data_candidate; load, merge, or document exclusion rationale."
        )

    return {
        "status": "partial_raw_coverage" if requires_review else "complete_raw_coverage",
        "loaded_files": [loaded_file_name],
        "loadable_files": loadable_entries,
        "unloaded_loadable_files": unloaded_files,
        "selected_sheets": selected_sheets,
        "unselected_data_candidate_sheets": unselected_candidate_sheets,
        "requires_review": requires_review,
        "recommendations": recommendations,
    }


def _format_raw_data_coverage_markdown(coverage: dict[str, Any]) -> str:
    """Render raw workbook/sheet coverage as a human-readable artifact."""
    lines = [
        "# Raw Data Coverage",
        "",
        f"- **Status:** {coverage.get('status', 'unknown')}",
        f"- **Requires review:** {'yes' if coverage.get('requires_review') else 'no'}",
        f"- **Loaded files:** {', '.join(coverage.get('loaded_files') or []) or 'none'}",
    ]
    unloaded = coverage.get("unloaded_loadable_files") or []
    if unloaded:
        lines.append(f"- **Unloaded loadable files:** {', '.join(str(item) for item in unloaded)}")
    selected_sheets = coverage.get("selected_sheets") or []
    if selected_sheets:
        lines.append("")
        lines.append("## Selected Sheets")
        for item in selected_sheets:
            lines.append(
                f"- {item.get('file_name')}: {item.get('sheet_name')} "
                f"({item.get('row_count', '?')} rows x {item.get('column_count', '?')} columns)"
            )
    unselected = coverage.get("unselected_data_candidate_sheets") or []
    if unselected:
        lines.append("")
        lines.append("## Unselected Data-Candidate Sheets")
        for item in unselected:
            lines.append(
                f"- {item.get('file_name')}: {item.get('sheet_name')} "
                f"({item.get('row_count', '?')} rows x {item.get('column_count', '?')} columns; "
                f"score={item.get('score', 'NA')})"
            )
    recommendations = coverage.get("recommendations") or []
    if recommendations:
        lines.append("")
        lines.append("## Recommendations")
        for item in recommendations:
            lines.append(f"- {item}")
    return "\n".join(lines) + "\n"


def register_discovery_tools(server: Any) -> None:
    """Register data discovery MCP tools."""

    @server.tool()
    def scan_data_folder(directory: str = "data/rawdata") -> str:
        """掃描指定目錄，列出所有可分析的資料檔案。

        支援格式: CSV, Excel (.xlsx/.xls), Parquet, SAS (.sas7bdat),
        SPSS (.sav), Stata (.dta), TSV。自動檢查 H-001 (≤500MB) 和 H-002 (格式白名單)。

        Args:
            directory: 要掃描的資料目錄路徑，如 "data/rawdata" 或 "/mnt/data"（預設: data/rawdata）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            fmt_table,
        )
        from pathlib import Path

        log_tool_call("scan_data_folder", {"directory": directory})

        try:
            from rde.infrastructure.adapters import PandasLoader
            from rde.application.use_cases.discover_data import DiscoverDataUseCase

            if not Path(directory).exists():
                return fmt_error(f"目錄不存在: {directory}")

            loader = PandasLoader()
            use_case = DiscoverDataUseCase(loader)
            files = use_case.execute(Path(directory))

            if not files:
                return fmt_error(f"目錄 `{directory}` 中沒有可分析的檔案。")

            loadable = sum(1 for f in files if f.is_loadable)
            rejected = sum(1 for f in files if not f.is_loadable)

            headers = ["檔案", "格式", "大小 (MB)", "狀態", "原因"]
            rows = []
            for f in files:
                size_mb = round(f.file_size_bytes / (1024 * 1024), 2)
                status = "✅" if f.is_loadable else "❌"
                reason = f.rejection_reason or ""
                rows.append([f.file_name, f.file_format, size_mb, status, reason])

            table = fmt_table(headers, rows)

            log_tool_result("scan_data_folder", f"{loadable} loadable, {rejected} rejected")

            return (
                f"# 📂 資料目錄掃描 — `{directory}`\n\n"
                f"- **可載入:** {loadable} 個\n"
                f"- **被拒絕:** {rejected} 個\n\n"
                f"{table}\n\n"
                f"**下一步:** 使用 `load_dataset(file_path)` 載入資料，"
                f"或 `run_intake()` 執行完整收件流程。"
            )

        except Exception as e:
            log_tool_error("scan_data_folder", e, {"directory": directory})
            return fmt_error(f"掃描失敗: {e}")

    @server.tool()
    def load_dataset(
        file_path: str,
        encoding: str | None = None,
        sheet_name: str | None = None,
        allow_pii: bool = False,
        pii_release_reason: str | None = None,
    ) -> str:
        """載入資料集到記憶體，執行格式與大小的安全檢查。

        自動執行 H-001 (檔案大小 ≤500MB)、H-002 (格式白名單)、
        H-004 (PII 偵測 — 預設阻擋) 檢查。

        Args:
            file_path: 資料檔案路徑，如 "data/rawdata/patient_data.csv"
            encoding: 檔案編碼，如 "utf-8"、"big5"、"shift_jis"（可選，自動偵測）
            sheet_name: Excel 工作表名稱，僅 .xlsx/.xls 檔案適用（可選，預設讀取第一個工作表）
            allow_pii: 是否允許載入含疑似 PII 的資料（預設 false，需明確設為 true 才放行 H-004）
            pii_release_reason: 放行理由，偵測到疑似 PII 且 allow_pii=true 時必填；請勿填入個資
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            fmt_table,
        )
        from rde.interface.mcp.tools._shared.project_context import link_dataset_to_project
        from pathlib import Path

        log_tool_call("load_dataset", {"file_path": file_path})

        try:
            from rde.infrastructure.adapters import PandasLoader
            from rde.domain.models.dataset import Dataset, DatasetMetadata
            from rde.application.session import get_session

            path = Path(file_path)
            if not path.exists():
                return fmt_error(f"檔案不存在: {file_path}")

            metadata = DatasetMetadata(
                file_path=path,
                file_format=path.suffix.lstrip(".").lower(),
                file_size_bytes=path.stat().st_size,
                encoding=encoding,
                sheet_name=sheet_name,
            )

            dataset = Dataset(metadata=metadata)
            errors = dataset.validate_loadable()
            if errors:
                return fmt_error("資料集無法載入", "; ".join(errors))

            loader = PandasLoader()
            df, variables, row_count, report = loader.load(metadata)
            dataset.mark_loaded(variables, row_count)
            dataset.tags["normalization_report"] = report.as_dict()

            pii_vars = [v.name for v in variables if v.is_pii_suspect]
            pii_allowed, pii_error, pii_detail, pii_warning = _pii_gate_message(
                pii_vars, allow_pii=allow_pii, context=""
            )
            if not pii_allowed:
                return fmt_error(
                    pii_error,
                    detail=pii_detail,
                    suggestion="先匿名化資料，或在明確知情下以 allow_pii=true 重新呼叫。",
                )

            session = get_session()
            linked_project = None
            if session.active_project_id:
                try:
                    linked_project = session.get_project()
                except KeyError:
                    linked_project = None
            if pii_vars:
                release, refusal = _record_pii_release(
                    linked_project,
                    tool="load_dataset",
                    source=_source_identity(path, sheet_name),
                    columns=pii_vars,
                    reason=pii_release_reason,
                )
                if refusal:
                    return fmt_error(
                        "[H-004] 已停止載入。", refusal, code="PII_RELEASE_NOT_RECORDED"
                    )
                dataset.tags["pii_release"] = release

            session.register_dataset(dataset, df)
            if linked_project is not None:
                link_dataset_to_project(linked_project, dataset.id)

            headers = ["變數", "dtype", "類型", "缺失", "唯一值"]
            rows = [
                [v.name, v.dtype, v.variable_type.value, v.n_missing, v.n_unique] for v in variables
            ]
            table = fmt_table(headers, rows)

            log_tool_result("load_dataset", f"{row_count} rows, {len(variables)} vars")

            linked_project_text = ""
            if linked_project is not None:
                linked_project_text = f"- **綁定專案:** `{linked_project.id}`\n"

            return (
                f"✅ 資料集載入成功！\n\n"
                f"- **資料集 ID:** `{dataset.id}`\n"
                f"- **檔案:** {path.name}\n"
                f"- **列數:** {row_count:,}\n"
                f"- **變數數:** {len(variables)}\n"
                f"{linked_project_text}"
                f"{pii_warning}\n"
                f"{table}\n\n"
                f"**下一步:** 使用 `build_schema()` 建立完整 schema，"
                f"或 `profile_dataset()` 產生 profiling 報告。"
            )

        except Exception as e:
            log_tool_error("load_dataset", e, {"file_path": file_path})
            return fmt_error(f"載入失敗: {e}")

    @server.tool()
    def run_intake(
        directory: str = "data/rawdata",
        project_id: str | None = None,
        allow_pii: bool = False,
        sheet_name: str | None = None,
        prepared_source: dict | None = None,
        pii_policy: str = "block",
        privacy: dict | None = None,
        pii_release_reason: str | None = None,
    ) -> str:
        """執行完整收件流程（Phase 1 orchestration）。

        自動執行: 掃描目錄 → 格式檢查 (H-002) → 大小檢查 (H-001) → PII 初篩 (H-004)
        → 載入第一個可用的資料集 → 儲存 intake_report.json artifact。

        Args:
            directory: 原始資料目錄路徑，如 "data/rawdata"（預設: data/rawdata）
            project_id: 專案 ID，用於關聯 intake artifact（可選，如已呼叫 init_project）
            pii_policy: block（預設）或 pseudonymize；後者自動建立穩定研究代碼，保留原始來源及臨床日期並記錄限制。
            privacy: 已保存的原始來源綁定處理規格；重跑須用同一規格與私密研究金鑰。
            allow_pii: 是否允許載入含疑似 PII 的資料（預設 false，需明確設為 true 才放行 H-004）
            pii_release_reason: 放行理由，偵測到疑似 PII 且 allow_pii=true 時必填；請勿填入個資
            sheet_name: 明確選取 Excel 工作表；收件紀錄會保存此選擇供 session 恢復使用。
            prepared_source: 已核准資料的 bundle_path、bundle_sha256、release_sha256；驗證完整來源包並原樣載入，不再次猜測欄名、型別或缺值。
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            ensure_project_context,
        )
        from rde.interface.mcp.tools._shared.project_context import (
            link_dataset_to_project,
            persist_project,
        )
        from pathlib import Path
        from datetime import datetime

        log_tool_call("run_intake", {"directory": directory, "project_id": project_id})

        try:
            from rde.infrastructure.adapters import PandasLoader
            from rde.application.use_cases.discover_data import DiscoverDataUseCase
            from rde.domain.models.dataset import Dataset, DatasetMetadata
            from rde.domain.models.project import ProjectStatus
            from rde.application.session import get_session
            from rde.application.pipeline import PipelinePhase, PhaseResult
            from rde.infrastructure.persistence.artifact_store import ArtifactStore

            if not Path(directory).exists():
                return fmt_error(f"目錄不存在: {directory}")

            if project_id is not None:
                ok_project, project_msg, _ = ensure_project_context(project_id)
                if not ok_project:
                    return fmt_error(project_msg)

            if pii_policy not in {"block", "pseudonymize"} or (
                privacy is not None and pii_policy != "pseudonymize"
            ):
                return fmt_error("Invalid privacy policy.", code="INVALID_PRIVACY_POLICY")

            # Step 1: Scan
            loader = PandasLoader()
            use_case = DiscoverDataUseCase(loader)
            files = use_case.execute(Path(directory))

            loadable_files = [f for f in files if f.is_loadable]
            rejected_files = [f for f in files if not f.is_loadable]

            if not loadable_files:
                rejection_details = "\n".join(
                    f"- {f.file_name}: {f.rejection_reason}" for f in rejected_files
                )
                return fmt_error(
                    f"目錄 `{directory}` 中沒有可載入的檔案。",
                    rejection_details if rejection_details else "",
                    "請確認檔案格式 (H-002) 與大小限制 (H-001)。",
                )

            # Step 2: Load first available file
            first_file = loadable_files[0]
            path = Path(first_file.file_path)
            preparation = None
            if prepared_source is not None:
                if (
                    set(prepared_source) != {"bundle_path", "bundle_sha256", "release_sha256"}
                    or len(loadable_files) != 1
                    or sheet_name is not None
                ):
                    return fmt_error(
                        "核准資料收件需要完整來源包參照及唯一的 CSV 檔案。",
                        code="INVALID_PREPARED_SOURCE",
                    )
                ok_project, project_msg, prepared_project = ensure_project_context(project_id)
                if not ok_project or prepared_project is None:
                    return fmt_error(project_msg, code="INVALID_PREPARED_SOURCE")
                from rde.infrastructure.preparation.portable import import_bundle

                preparation = import_bundle(
                    prepared_project,
                    prepared_source["bundle_path"],
                    prepared_source["bundle_sha256"],
                    prepared_source["release_sha256"],
                )
            metadata = DatasetMetadata(
                file_path=path,
                file_format=path.suffix.lstrip(".").lower(),
                file_size_bytes=path.stat().st_size,
                sheet_name=sheet_name,
                preparation=preparation,
                privacy=privacy,
            )
            dataset = Dataset(metadata=metadata)
            source_identity = _source_identity(path, sheet_name)
            df, variables, row_count, report = loader.load(metadata)
            if _source_identity(path, sheet_name) != source_identity:
                return fmt_error("讀取期間來源檔案已改變，請重新收件。", code="SOURCE_CHANGED")
            if pii_policy == "pseudonymize" and privacy is None:
                from rde.infrastructure.adapters.privacy import propose_privacy, apply_privacy

                metadata.privacy = propose_privacy(df, source_identity["sha256"])
                df, variables = apply_privacy(df, variables, metadata.privacy, source_path=path)
            dataset.mark_loaded(variables, row_count)
            normalization = report.as_dict()
            dataset.tags["normalization_report"] = normalization
            raw_coverage = _build_raw_data_coverage(
                loadable_files=loadable_files,
                loaded_file_name=first_file.file_name,
                normalization=normalization,
            )

            # Step 3: PII check (H-004)
            pii_vars = [
                v.name for v in variables if v.is_pii_suspect and not v.extra.get("privacy_action")
            ]
            pii_allowed, pii_error, pii_detail, pii_warning = _pii_gate_message(
                pii_vars,
                allow_pii=allow_pii,
                context=f" ({first_file.file_name})",
            )
            if not pii_allowed:
                return fmt_error(
                    pii_error,
                    detail=pii_detail,
                    suggestion="先匿名化原始資料，或在明確知情下以 allow_pii=true 重新呼叫 run_intake()。",
                )

            pii_release = None
            if pii_vars:
                _, _, release_project = ensure_project_context(project_id)
                pii_release, refusal = _record_pii_release(
                    release_project,
                    tool="run_intake",
                    source=source_identity,
                    columns=pii_vars,
                    reason=pii_release_reason,
                )
                if refusal:
                    return fmt_error(
                        "[H-004] 已停止載入。", refusal, code="PII_RELEASE_NOT_RECORDED"
                    )

            session = get_session()
            session.register_dataset(dataset, df)

            # Step 4: Save intake artifact
            intake_report = {
                "source": source_identity,
                "directory": str(directory),
                "total_files": len(files),
                "loadable": len(loadable_files),
                "rejected": len(rejected_files),
                "loaded_file": first_file.file_name,
                "sheet_name": sheet_name,
                "dataset_id": dataset.id,
                "row_count": row_count,
                "column_count": len(variables),
                "normalization": normalization,
                "raw_data_coverage": raw_coverage,
                "pii_suspects": pii_vars,
                **({"pii_release": pii_release} if pii_release else {}),
                **({"privacy": metadata.privacy} if metadata.privacy else {}),
                "rejections": [
                    {"file": f.file_name, "reason": f.rejection_reason} for f in rejected_files
                ],
                "timestamp": datetime.now().isoformat(),
                **({"preparation": preparation} if preparation else {}),
            }
            dataset.tags["intake_report"] = intake_report

            # Save artifact if project exists
            ok, _, project = ensure_project_context(project_id)
            if ok and project is not None:
                store = ArtifactStore(project.artifacts_dir)
                if metadata.privacy:
                    store.save(
                        PipelinePhase.DATA_INTAKE,
                        "privacy_receipt.json",
                        {
                            **metadata.privacy,
                            "rows": row_count,
                            "columns_count": len(variables),
                            "original_source": source_identity,
                        },
                    )
                    store.save(
                        PipelinePhase.DATA_INTAKE, "research_view.csv", df.to_csv(index=False)
                    )
                store.save(PipelinePhase.DATA_INTAKE, "intake_report.json", intake_report)
                store.save(PipelinePhase.DATA_INTAKE, "raw_data_coverage.json", raw_coverage)
                store.save(
                    PipelinePhase.DATA_INTAKE,
                    "raw_data_coverage.md",
                    _format_raw_data_coverage_markdown(raw_coverage),
                )

                pipeline = session.get_pipeline(project.id)
                pipeline.mark_started(PipelinePhase.DATA_INTAKE)
                pipeline.mark_completed(
                    PhaseResult(
                        phase=PipelinePhase.DATA_INTAKE,
                        completed_at=datetime.now(),
                        success=True,
                        artifacts={"intake_report.json": ""},
                    )
                )
                link_dataset_to_project(project, dataset.id)
                project.advance_to(ProjectStatus.DATA_INTAKE)
                persist_project(project)

            rejected_info = ""
            if rejected_files:
                rejected_info = "\n**被拒絕的檔案:**\n" + "\n".join(
                    f"- {f.file_name}: {f.rejection_reason}" for f in rejected_files
                )
            coverage_warning = ""
            if raw_coverage.get("requires_review"):
                unloaded = raw_coverage.get("unloaded_loadable_files") or []
                unselected = raw_coverage.get("unselected_data_candidate_sheets") or []
                coverage_warning = (
                    "\n⚠️ **Raw coverage 需要確認:** "
                    f"尚有 {len(unloaded)} 個可載入檔案與 "
                    f"{len(unselected)} 個 data-like 分頁未納入本次 loaded dataset。"
                    "\n請檢查 `raw_data_coverage.json`，後續報告不可宣稱已完整覆蓋全部 raw data。"
                )

            log_tool_result("run_intake", f"loaded {first_file.file_name}, {row_count} rows")

            return (
                f"✅ 收件流程完成 (Phase 1)\n\n"
                f"## 掃描結果\n"
                f"- **目錄:** `{directory}`\n"
                f"- **可載入:** {len(loadable_files)} / {len(files)} 個檔案\n\n"
                f"## 已載入\n"
                f"- **檔案:** {first_file.file_name}\n"
                f"- **資料集 ID:** `{dataset.id}`\n"
                f"- **列數:** {row_count:,}\n"
                f"- **變數數:** {len(variables)}\n"
                f"{pii_warning}{coverage_warning}{rejected_info}\n\n"
                f"**下一步:** 使用 `build_schema()` 建立 schema (Phase 2)。"
            )

        except Exception as e:
            log_tool_error("run_intake", e, {"directory": directory})
            return fmt_error(f"收件流程失敗: {e}")

    @server.tool()
    def build_schema(
        dataset_id: str | None = None,
        project_id: str | None = None,
    ) -> str:
        """建立完整 schema — 型別推論 + 變數分類 + 基礎統計（Phase 2 orchestration）。

        對已載入資料集進行自動型別推論、變數分類（連續/類別/二元/序數/日期/ID），
        並計算基礎統計量。結果儲存為 schema.json artifact。

        Args:
            dataset_id: 資料集 ID（可選，預設使用第一個）
            project_id: 專案 ID（可選）
        """
        from rde.interface.mcp.tools._shared import (
            log_tool_call,
            log_tool_result,
            log_tool_error,
            fmt_error,
            fmt_table,
            ensure_dataset,
            ensure_project_context,
            ensure_phase_ready,
        )
        from rde.interface.mcp.tools._shared.project_context import (
            link_dataset_to_project,
            persist_project,
        )
        from datetime import datetime

        log_tool_call("build_schema", {"dataset_id": dataset_id})

        try:
            import pandas as pd
            from rde.application.session import get_session
            from rde.application.pipeline import PipelinePhase, PhaseResult
            from rde.domain.models.project import ProjectStatus
            from rde.domain.models.variable import VariableType
            from rde.infrastructure.persistence.artifact_store import ArtifactStore
            from rde.domain.services.variable_classifier import VariableClassifier

            ok_p, _, project = ensure_project_context(project_id)
            if ok_p and project is not None:
                phase_ok, phase_msg, project, _ = ensure_phase_ready(
                    PipelinePhase.SCHEMA_REGISTRY,
                    project_id=project.id,
                )
                if not phase_ok:
                    return fmt_error(phase_msg)
            ok, msg, entry = ensure_dataset(dataset_id, project=project if ok_p else None)
            if not ok or entry is None:
                return fmt_error(msg)

            ds = entry.dataset
            df = entry.dataframe

            # ── Phase 2: Re-classify variables with sample_values ───
            # Phase 1 classification was fast (dtype-only).
            # Phase 2 does DEEP inference using actual sample values.
            classifier = VariableClassifier()
            reclassified: list[str] = []

            for i, v in enumerate(ds.variables):
                if v.name not in df.columns:
                    continue
                col = df[v.name]
                samples = col.dropna().head(20).tolist()

                new_var = classifier.classify(
                    name=v.name,
                    dtype=str(col.dtype),
                    n_unique=int(col.nunique()),
                    n_total=len(df),
                    sample_values=samples,
                )
                from rde.infrastructure.adapters.privacy import protected_variable

                new_var = protected_variable(v, new_var)
                new_var.n_missing = int(col.isna().sum())
                new_var.role = v.role  # preserve user-set role

                if new_var.variable_type != v.variable_type:
                    reclassified.append(
                        f"{v.name}: {v.variable_type.value} → {new_var.variable_type.value}"
                    )
                ds.variables[i] = new_var

            # ── Build schema with basic descriptive stats ───────────
            schema: dict = {
                "dataset_id": ds.id,
                "row_count": ds.row_count,
                "column_count": len(ds.variables),
                "variables": [],
                **({"privacy": ds.metadata.privacy} if ds.metadata and ds.metadata.privacy else {}),
                "created_at": datetime.now().isoformat(),
            }

            headers = ["變數", "dtype", "類型", "缺失率", "唯一值", "PII"]
            rows = []
            for v in ds.variables:
                missing_rate = round(v.n_missing / ds.row_count, 4) if ds.row_count > 0 else 0
                var_info: dict = {
                    "name": v.name,
                    "dtype": v.dtype,
                    "variable_type": v.variable_type.value,
                    "role": v.role.value,
                    "n_missing": v.n_missing,
                    "missing_rate": missing_rate,
                    "n_unique": v.n_unique,
                    "is_pii_suspect": v.is_pii_suspect,
                    **(
                        {"privacy_action": v.extra["privacy_action"]}
                        if v.extra.get("privacy_action")
                        else {}
                    ),
                }

                # Add descriptive stats only for numeric measurement variables.
                if (
                    v.name in df.columns
                    and pd.api.types.is_numeric_dtype(df[v.name])
                    and v.variable_type in {VariableType.CONTINUOUS, VariableType.BIOMARKER}
                ):
                    desc = df[v.name].describe()
                    var_info["stats"] = {
                        "mean": finite_stat(desc.get("mean"), 4),
                        "std": finite_stat(desc.get("std"), 4),
                        "min": finite_stat(desc.get("min")),
                        "max": finite_stat(desc.get("max")),
                        "median": finite_stat(desc.get("50%")),
                    }

                schema["variables"].append(var_info)
                pii_flag = "⚠️" if v.is_pii_suspect else ""
                rows.append(
                    [
                        v.name,
                        v.dtype,
                        v.variable_type.value,
                        f"{missing_rate:.1%}",
                        v.n_unique,
                        pii_flag,
                    ]
                )

            table = fmt_table(headers, rows)
            ds.tags["schema_registry"] = schema
            ds.tags["schema_built_at"] = schema["created_at"]

            # Save artifact if project exists
            if ok_p and project is not None:
                session = get_session()
                store = ArtifactStore(project.artifacts_dir)
                store.save(PipelinePhase.SCHEMA_REGISTRY, "schema.json", schema)

                pipeline = session.get_pipeline(project.id)
                pipeline.mark_started(PipelinePhase.SCHEMA_REGISTRY)
                pipeline.mark_completed(
                    PhaseResult(
                        phase=PipelinePhase.SCHEMA_REGISTRY,
                        completed_at=datetime.now(),
                        success=True,
                        artifacts={"schema.json": ""},
                    )
                )
                link_dataset_to_project(project, ds.id)
                project.advance_to(ProjectStatus.SCHEMA_REGISTRY)
                persist_project(project)

            log_tool_result(
                "build_schema", f"{len(ds.variables)} variables, {len(reclassified)} reclassified"
            )

            reclass_info = ""
            if reclassified:
                reclass_info = (
                    "\n### 🔄 重新分類的變數\n" + "\n".join(f"- {r}" for r in reclassified) + "\n"
                )

            return (
                f"✅ Schema 建立完成 (Phase 2)\n\n"
                f"- **資料集:** `{ds.id}`\n"
                f"- **列數:** {ds.row_count:,}\n"
                f"- **變數數:** {len(ds.variables)}\n"
                f"- **重新分類:** {len(reclassified)} 個\n"
                f"{reclass_info}\n"
                f"{table}\n\n"
                f"**下一步:** 使用 `profile_dataset()` 產生完整 profiling，"
                f"或 `align_concept()` 進行概念對齊 (Phase 3)。"
            )

        except Exception as e:
            log_tool_error("build_schema", e)
            return fmt_error(f"Schema 建立失敗: {e}")
