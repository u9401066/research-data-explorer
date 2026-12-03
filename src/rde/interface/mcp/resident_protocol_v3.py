"""Typed descriptive intents, scoped editorial evidence and bounded resident revision tasks."""

from hashlib import sha256
from collections import Counter
from urllib.parse import urlsplit
import json
import re

from rde.interface.mcp.resident_reasoning import LIMITS, sentence_slices
from rde.interface.mcp.resident_citations import (
    METRICS,
    INLINE_REFERENCE,
    contrast_direction,
    matches_authored_number,
    render,
)
from rde.interface.mcp.resident_claim_context import clauses, qualified_relation
from rde.interface.mcp.resident_numbers import FOLD
from rde.interface.mcp.resident_tables import display_stat

MAX_PARAGRAPH_ATTEMPTS = 12
MIN_PROSE_LENGTH = 120
MAX_PROSE_LENGTH = 230
MAX_REPLACEMENT_LENGTH = 120
MIN_HAN = 90
MIN_DISTINCT_HAN = 35
LENGTH_ISSUES = {"INSUFFICIENT_OR_PADDED_PROSE", "PARAGRAPH_LENGTH_SCOPE"}
EDITORIAL_SCOPE = {
    "population": "approved_population",
    "dictionary": "approved_dictionary",
    "group_column": "group_column",
    "measure_column": "measure_column",
    "group_levels": "observed_group_levels",
    "measurement_unit": "measurement_unit",
    "methods": "available_methods",
    "relations": "computed_relations",
    "not_measured": "not_measured",
}
FOCUS_STATISTICS = {
    "data_quality": {"rows", "complete", "missing_group", "missing_measure"},
    "group_completeness": {"rows", "observed", "missing", "observed_percent", "missing_percent"},
    "group_estimates": {"mean"},
    "distribution": {"median", "min", "max"},
    "group_spread": {"q1", "q3", "iqr", "sd"},
    "group_contrasts": {"mean_difference", "median_difference"},
}


def empty_presentation():
    return {"evidence_ids": [], "group_table": False, "source_ids": [], "link_source": False}


def sentence_edit_limits(sentences, target):
    """Derive replacement limits from the exact slices preserved outside the edit."""
    written = [i for i, part in enumerate(sentences) if re.search(r"\w", part)]
    retained = len(written) - int(target in written)
    minimum = max(0, 2 - retained)
    return {
        "base_written": len(written),
        "retained_written": retained,
        "minimum": minimum,
        "maximum": max(1, minimum),
        "max_codepoints": MAX_PROSE_LENGTH if minimum == 2 else MAX_REPLACEMENT_LENGTH,
    }


def presentation_schema(
    evidence, sources, table, target=None, *, require_boundary=False, limits=None
):
    def ids(keys, maximum):
        return {
            "type": "array",
            "uniqueItems": True,
            "maxItems": min(maximum, len(keys)),
            "items": {"type": "string", **({"enum": list(keys)} if keys else {})},
        }

    props = {
        "evidence_ids": ids(evidence, 3),
        "source_ids": ids(sources, 2),
        "group_table": {"type": "boolean", "enum": [False, True] if table else [False]},
        "link_source": {"type": "boolean"},
    }
    if target is None:
        props["prose"] = {
            "type": "string",
            "minLength": MIN_PROSE_LENGTH,
            "maxLength": MAX_PROSE_LENGTH,
        }
    else:
        text = {
            "type": "string",
            "maxLength": limits["max_codepoints"] if limits else MAX_REPLACEMENT_LENGTH,
        }
        if limits and limits["minimum"] == 2:
            text.update(minLength=4, pattern=r"^([^。！？!?\r\n]+[。！？!?]){2}$")
        elif require_boundary:
            text["pattern"] = (
                r"^[^。！？!?\r\n]+[。！？!?]$"
                if limits and limits["minimum"]
                else r"^([^。！？!?\r\n]*[。！？!?])?$"
            )
        if limits and limits["minimum"] == 1:
            text["minLength"] = 2 if require_boundary else 1
        props["edits"] = {
            "type": "array",
            "minItems": 1,
            "maxItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "sentence": {"type": "integer", "const": target},
                    "text": text,
                },
                "required": ["sentence", "text"],
                "additionalProperties": False,
            },
        }
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


def parse_author(raw, draft):
    obj = json.loads(raw)
    t = draft.get("repair_target", {}).get("sentence")
    presentation = empty_presentation()
    if not isinstance(obj, dict) or set(obj) != set(presentation) | (
        {"prose"} if t is None else {"edits"}
    ):
        raise ValueError("INVALID_AUTHOR_ENVELOPE")
    for k, options, cap in (
        ("evidence_ids", draft["editor_evidence"], 3),
        ("source_ids", draft["source_dictionary"], 2),
    ):
        ids = obj[k]
        if (
            not isinstance(ids, list)
            or len(ids) > cap
            or not all(isinstance(i, str) and i in options for i in ids)
            or len(set(ids)) != len(ids)
        ):
            raise ValueError("INVALID_PRESENTATION_IDS")
    if (
        type(obj["link_source"]) is not bool
        or type(obj["group_table"]) is not bool
        or obj["group_table"] not in draft["response_schema"]["properties"]["group_table"]["enum"]
    ):
        raise ValueError("INVALID_PRESENTATION_CHOICE")
    presentation = {k: obj[k] for k in presentation}
    if t is None:
        prose = obj["prose"]
        if not isinstance(prose, str) or len(prose) > 5000:
            raise ValueError("INVALID_AUTHOR_PROSE")
        return prose, presentation
    edits = obj["edits"]
    if (
        not isinstance(edits, list)
        or len(edits) != 1
        or not isinstance(edits[0], dict)
        or set(edits[0]) != {"sentence", "text"}
    ):
        raise ValueError("INVALID_TARGETED_EDIT")
    e = edits[0]
    if (
        type(e["sentence"]) is not int
        or e["sentence"] != t
        or not isinstance(e["text"], str)
        or len(e["text"]) > 5000
    ):
        raise ValueError("INVALID_TARGETED_EDIT")
    parts = draft["sentences"].copy()
    replacement = e["text"]
    if draft.get("editorial_basis_version") == 1:
        limits = (
            sentence_edit_limits(parts, t) if draft.get("sentence_recovery_version") == 1 else None
        )
        if limits and (
            parts != sentence_slices("".join(parts))
            or draft["repair_target"].get("sentence_limits") != limits
        ):
            raise ValueError("INVALID_REPAIR_CONTRACT")
        cap = limits["max_codepoints"] if limits else MAX_REPLACEMENT_LENGTH
        chunks = sentence_slices(replacement.rstrip('」』）”’" \t'))
        if len(replacement) > cap or "\n" in replacement or "\r" in replacement:
            raise ValueError("INVALID_TARGETED_EDIT")
        if len(chunks) > (limits["maximum"] if limits else 1):
            raise ValueError("INVALID_TARGETED_EDIT")
        if limits:
            written = sum(bool(re.search(r"\w", part)) for part in chunks)
            if written < limits["minimum"] or (
                limits["minimum"] == 2 and not replacement.endswith(tuple("。！？!?"))
            ):
                raise ValueError("INVALID_SENTENCE_COUNT_EDIT")
    if draft.get("edit_boundary_version") == 1 and t < len(parts) - 1:
        replacement = e["text"]
        if replacement and replacement[-1] not in "。！？!?":
            raise ValueError("INVALID_SENTENCE_BOUNDARY")
    parts[t] = e["text"]
    return "".join(parts), presentation


def compose(prose, presentation, cards, scope):
    base, changes = render(prose, cards, scope)
    out = []
    ids = presentation["evidence_ids"]
    if ids:
        bits = []
        for id_ in ids:
            card = cards[id_[1:]]
            dims = []
            if card.get("group") is not None:
                dims.append(str(card["group"]) + "組")
            if card.get("reference_group") is not None:
                dims.append("減參照" + str(card["reference_group"]) + "組")
            dims.append(card["statistic_title"])
            bits.append(" ".join(dims) + " " + display_stat(card) + "[" + id_ + "] " + card["unit"])
        out.append(
            {"kind": "evidence", "id": ",".join(ids), "rendered": "依據：" + "；".join(bits)}
        )
    sequence = [("table", "group_table")] if presentation["group_table"] else []
    sequence.extend(("dictionary", id_) for id_ in presentation["source_ids"])
    if presentation["link_source"]:
        sequence.append(("source", "source"))
    for kind, id_ in sequence:
        value, _ = render("{{" + id_ + "}}", cards, scope)
        out.append({"kind": kind, "id": id_, "rendered": value})
    return base + "".join("\n\n" + a["rendered"] for a in out), changes, out


FIELDS = {
    "data_quality": (
        "source_rows",
        "audit_dataset_denominators",
        ("rows", "missing_group", "missing_measure", "complete"),
    ),
    "group_estimates": ("group", "describe_group_means", ("rows", "observed", "mean")),
    "distribution": ("group", "describe_location_and_range", ("observed", "median", "min", "max")),
    "group_spread": (
        "group",
        "describe_within_group_variability",
        ("observed", "q1", "q3", "iqr", "sd"),
    ),
    "group_completeness": (
        "group",
        "audit_measurement_coverage",
        ("rows", "observed", "missing", "observed_percent", "missing_percent"),
    ),
    "group_contrasts": (
        "comparison_minus_reference",
        "describe_signed_group_differences",
        ("mean_difference", "median_difference"),
    ),
}
BASIS = {
    "rows": "all_assigned_rows",
    "observed": "assigned_rows_with_measure",
    "complete": "rows_with_both_columns",
    "missing_group": "rows_without_group",
    "missing_measure": "rows_without_measure",
    "missing": "assigned_rows_without_measure",
}


def capabilities(scope, definitions):
    out = {}
    for action, (level, purpose, fields) in FIELDS.items():
        specs = {}
        for field in fields:
            kind = (
                "count"
                if field in BASIS
                else "percentage"
                if field.endswith("_percent")
                else "signed_difference"
                if field.endswith("_difference")
                else "measurement"
            )
            spec = {
                "field": field,
                "level": level,
                "kind": kind,
                "unit": {"count": "筆", "percentage": "%"}.get(kind, scope["unit"]),
            }
            if kind == "count":
                spec["basis"] = (
                    "all_source_rows" if (level, field) == ("source_rows", "rows") else BASIS[field]
                )
            elif kind == "percentage":
                spec.update(numerator=field.removesuffix("_percent"), denominator="rows")
            elif kind == "signed_difference":
                spec["direction"] = "comparison_minus_reference"
            specs[action + "." + field] = spec
        out[action] = {
            "purpose": purpose,
            "fields": specs,
            "outputs": definitions[action],
            "limits": LIMITS[action],
        }
    return out


def choice_schema(available, contracts, prior):
    props = {
        "action": {"type": "string", "enum": available},
        "purpose": {"type": "string", "enum": [contracts[a]["purpose"] for a in available]},
        "intended_fields": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "string",
                "enum": [k for a in available for k in contracts[a]["fields"]],
            },
        },
        "reason": {"type": "string"},
    }
    if prior:
        props["evidence_use"] = {"type": "string", "enum": ["follow_up", "independent_check"]}
        props["unresolved_question"] = {"type": "string", "minLength": 8, "maxLength": 180}
        props["prior_refs"] = {
            "type": "array",
            "maxItems": 4,
            "items": {"type": "string", "enum": list(prior)},
        }
    return {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }


def intent_issues(choice, contracts, prior):
    action = choice["action"]
    contract = contracts[action]

    def problem(code, repair):
        return [{"issue": code, "repair": repair, "capability": contract}]

    supported = {"action", "intended_fields", "purpose", "reason"}
    if prior:
        supported.update(("evidence_use", "unresolved_question", "prior_refs"))
    if set(choice) - supported:
        return problem("INVALID_INTENT_KEYS", "只填原生 schema 中的鍵。")
    if choice.get("purpose") != contract["purpose"]:
        return problem("PURPOSE_OUTSIDE_ACTION", "此動作的授權用途為 " + contract["purpose"])
    fields = choice.get("intended_fields")
    if (
        not isinstance(fields, list)
        or not 1 <= len(fields) <= 6
        or not all(isinstance(f, str) and f in contract["fields"] for f in fields)
        or len(set(fields)) != len(fields)
    ):
        return problem(
            "FIELD_OUTSIDE_ACTION", "逐項選擇此動作輸出的完整 field ID，核對計數基準及單位。"
        )
    refs = choice.get("prior_refs", [])
    if (
        not isinstance(refs, list)
        or len(refs) > 4
        or not all(isinstance(f, str) and f in prior for f in refs)
        or len(set(refs)) != len(refs)
    ):
        return problem("PRIOR_EVIDENCE_NOT_OBSERVED", "僅可引用先前已取得的彙總卡。")
    if prior:
        kind = choice.get("evidence_use")
        if kind not in ("follow_up", "independent_check") or "prior_refs" not in choice:
            return problem(
                "EVIDENCE_USE_REQUIRED",
                "選 follow_up 或 independent_check，列出適用的 prior_refs；獨立檢查可填空陣列。",
            )
        question = choice.get("unresolved_question")
        if not isinstance(question, str) or not 8 <= len(question.strip()) <= 180:
            return problem(
                "UNRESOLVED_QUESTION_REQUIRED", "寫出這些欄位能檢查、而現有觀察仍未回答的具體問題。"
            )
        if kind == "follow_up" and (
            not refs
            or len(choice["reason"].strip()) < 8
            or choice["reason"].strip() == question.strip()
        ):
            return problem(
                "FOLLOW_UP_RELATION_REQUIRED",
                "指定先前的卡，於 reason 說明該觀察為何引出這個後續問題，分別填寫關係與待解問題。",
            )
    return []


def named_group_order(clause, refs, previous):
    """Return support for an explicit comparison of two named group centers."""
    levels = {
        str(v[k]) for v in previous.values() for k in ("group", "reference_group") if v.get(k)
    }
    names = "|".join(re.escape(level) for level in sorted(levels, key=len, reverse=True))
    group = rf"(?:(?:{names + '|' if names else ''}[A-Za-z0-9_-]+)\s*組|比較組|參照組)"
    metric = r"平均(?:數|值)?|均值|中位(?:數|值)?"
    match = re.search(
        rf"(?P<left>{group})(?:的|之)?(?P<metric>{metric})(?:更|明顯)?(?P<order>高於|低於|大於|小於|等於)(?P<right>{group})",
        clause,
    )
    if not match:
        match = re.search(
            rf"(?P<left>{group})(?:的|之)?(?P<metric>{metric})(?:較|比)(?P<right>{group})(?:的|之)?(?:{metric})?(?:更|為)?(?P<order>高|低|大|小|相等)",
            clause,
        )
    if (
        not match
        or qualified_relation(clause, match.start(), match.end())
        or re.search("是否|能否|若|假如|假設", clause[: match.end()])
    ):
        return None
    left, right = (
        match["left"].removesuffix("組").strip(),
        match["right"].removesuffix("組").strip(),
    )
    metric = "median" if match["metric"].startswith("中位") else "mean"
    expected = 1 if match["order"][0] in "高大" else -1 if match["order"][0] in "低小" else 0
    selected = [previous[k] for k in refs if k in previous]
    scalar = {
        v["group"]: v["value"]
        for v in selected
        if v.get("statistic") == metric and v.get("group") is not None
    }
    if left in scalar and right in scalar:
        return (scalar[left] > scalar[right]) - (scalar[left] < scalar[right]) == expected
    for card in selected:
        if card.get("statistic") != metric + "_difference":
            continue
        roles = {"比較": card["group"], "參照": card["reference_group"]}
        lhs, rhs = roles.get(left, left), roles.get(right, right)
        direction = (lhs, rhs)
        value = card["value"]
        if direction == (card["group"], card["reference_group"]):
            return (value > 0) - (value < 0) == expected
        if direction == (card["reference_group"], card["group"]):
            return (value < 0) - (value > 0) == expected
    return False


def prior_claim_issues(text, refs, previous):
    issues = []
    normalized = text.translate(FOLD)
    for match in re.finditer(
        r"(?<![A-Za-z0-9_])[RrＲｒ]([0-9]+\.[0-9]+)(?![A-Za-z0-9_])", normalized
    ):
        ref = "R" + match.group(1)
        if ref not in previous or ref not in refs:
            issues.append(
                {
                    "issue": "UNDECLARED_PRIOR_REFERENCE"
                    if ref in previous
                    else "PRIOR_EVIDENCE_NOT_OBSERVED",
                    "start": match.start(),
                    "end": match.end(),
                    "quote": text[match.start() : match.end()],
                    "reference": ref,
                    "repair": "若要引先前觀察，請從 prior_evidence 找出實際卡號並列入 prior_refs。",
                }
            )
    for start, end, clause in clauses(normalized):
        if named_group_order(clause, refs, previous) is False:
            issues.append(
                {
                    "issue": "PRIOR_CONTRAST_DIRECTION_UNVERIFIED",
                    "start": start,
                    "end": end,
                    "quote": text[start:end],
                    "repair": "核對同一中心指標的兩組原生估計或具名組差，請在 prior_refs 引明實際依據。",
                }
            )
        match = re.search(
            r"(?P<metric>平均(?:數|值)?|均值|中位(?:數|值)?)?(?:的|組間)?差(?:異|值|距)?(?:方向|結果|數值)?\s*(?:為|呈(?:現)?|是|顯示)\s*(?P<sign>正|負|零|0)(?:向|值|數)?",
            clause,
        )
        if not match or qualified_relation(clause, match.start(), match.end()):
            continue
        if re.search(r"若|假設|假如|是否|能否|尚待|尚未|有待", clause[: match.end()]) or re.match(
            r"(?:時|則)?(?:表示|意味|代表|即|定義)", clause[match.end() :]
        ):
            continue
        metric = match.group("metric")
        statistic = (
            ("median_difference" if metric.startswith("中位") else "mean_difference")
            if metric
            else None
        )
        candidates = [
            previous[k]
            for k in refs
            if k in previous
            and previous[k].get("statistic") in ("mean_difference", "median_difference")
            and (statistic is None or previous[k]["statistic"] == statistic)
        ]
        expected = {"正": 1, "負": -1, "零": 0, "0": 0}[match.group("sign")]
        if len(candidates) == 1:
            card = candidates[0]
            value = card["value"]
            if (value > 0) - (value < 0) == expected and contrast_direction(clause, card) in (
                "comparison_minus_reference",
                "unspecified",
            ):
                continue
        issues.append(
            {
                "issue": "PRIOR_CONTRAST_DIRECTION_UNVERIFIED",
                "start": start,
                "end": end,
                "quote": text[start:end],
                "repair": "若陳述已觀測的正負方向，請在 prior_refs 指明該項帶方向的差值卡並核對比較組減參照組；若尚未知，提出待檢查的問題。",
            }
        )
    return issues


def source_scope(scope, cards):
    urls = re.findall(r"https?://[A-Za-z0-9._~:/?#@!$&'*+,;=%-]+", scope["source_note"])
    groups = list(
        dict.fromkeys(
            c["value"]
            for c in cards.values()
            if c["label"].startswith("group_estimates/") and c["label"].endswith("/group")
        )
    )
    return {
        "source_sha256": scope["source"],
        "approved_dictionary": scope["source_note"],
        "source_urls": urls,
        "source_domains": sorted({urlsplit(u).hostname for u in urls if urlsplit(u).hostname}),
        "group_column": scope["group"],
        "observed_group_levels": groups,
        "measure_column": scope["measure"],
        "measurement_unit": scope["unit"],
        "approved_population": scope["population"],
        "count_unit": "資料列；觀測對象或重複量測關係依核准來源／資料字典判定。",
        "available_methods": list(FIELDS),
        "method_definitions": {
            "quantiles": {
                "method": "linear interpolation (type 7)",
                "rank_zero_based": "(n-1)*p",
                "q1": "p=0.25",
                "median": "p=0.5",
                "q3": "p=0.75",
            },
            "iqr": {"formula": "q3 - q1", "unit": scope["unit"]},
            "sd": {
                "formula": "sqrt(sum((x - mean)^2) / (n - 1))",
                "requires": "n >= 2 observed values",
                "unit": scope["unit"],
            },
            "missing_percent": {
                "formula": "100 * (rows - observed) / rows",
                "denominator": "assigned rows in this group",
                "unit": "%",
            },
            "observed_percent": {
                "formula": "100 * observed / rows",
                "denominator": "assigned rows in this group",
                "unit": "%",
            },
            "mean_difference": {
                "formula": "comparison mean - reference mean",
                "unit": scope["unit"],
            },
            "median_difference": {
                "formula": "comparison median - reference median",
                "unit": scope["unit"],
            },
        },
        "not_measured": [
            "隨機抽樣的代表性",
            "選樣偏差是否為零",
            "統計顯著性與信賴區間",
            "治療療效與因果效應",
            "未記載的設計程序或資料作者",
        ],
    }


def editing_evidence(cards, actions, *, turn=None):
    allowed = {a: FOCUS_STATISTICS[a] for a in actions}
    if turn == 6:
        allowed["distribution"] = {"median"}
    if turn == 9:
        allowed["distribution"] = {"median", "min", "max"}
    if turn == 12:
        allowed["group_completeness"] = {"missing", "missing_percent", "observed_percent"}
    return {
        "R" + k: {
            f: c[f]
            for f in (
                "statistic",
                "statistic_title",
                "group",
                "reference_group",
                "value",
                "unit",
                "measure_column",
                "group_column",
            )
            if f in c
        }
        for k, c in cards.items()
        if c["statistic"] in allowed.get(c["label"].split("/")[0], ())
        and type(c["value"]) in (int, float)
    }


def evidence_selection_feedback(previous, schema, target=None):
    """Explain a rejected inline choice against the real menu and the editable sentence."""
    if not previous or "INLINE_CARD_NOT_SELECTED" not in previous["result"]["issues"]:
        return None
    author = previous["author_source"]
    source_hash = sha256(author.encode()).hexdigest()
    if source_hash != previous["author_source_sha256"]:
        raise ValueError("Previous author bytes differ from their selection receipt")
    field = schema["properties"]["evidence_ids"]
    menu = set(field["items"].get("enum", ()))
    selected = previous["presentation"]["evidence_ids"]
    diagnostics = {
        (d.get("start"), d.get("end"), d.get("reference"))
        for d in previous["result"]["diagnostics"]
        if d["issue"] == "INLINE_CARD_NOT_SELECTED"
    }
    tokens = [(m.start(), m.end(), m[1] or m[2]) for m in INLINE_REFERENCE.finditer(author)]
    missing = [
        {"reference": ref, "start": a, "end": b, "selectable": ref in menu}
        for a, b, ref in tokens
        if ref not in selected and (a, b, ref) in diagnostics
    ]
    if not missing:
        return None
    kept = set()
    if target is not None:
        parts = sentence_slices(author)
        if type(target) is not int or not 0 <= target < len(parts):
            raise ValueError("Editable sentence is outside the previous author text")
        left = sum(map(len, parts[:target]))
        right = left + len(parts[target])
        for check in previous["result"].get("native_number_checks", ()):
            if check.get("verified") is True and check.get("author_source_sha256") == source_hash:
                a, b = check["start"], check["end"]
                if 0 <= a < b <= len(author) and author[a:b] == check["quote"]:
                    tokens.append((a, b, check["reference"]))
        kept = {ref for a, b, ref in tokens if ref in selected and (b <= left or a >= right)}
    available_missing = {row["reference"] for row in missing if row["selectable"]}
    limit = field["maxItems"]
    still_available = set(selected) & menu
    unavailable = sorted(set(selected) - menu)
    excess = max(0, len(still_available | available_missing) - limit)
    advice = []
    if unavailable:
        advice.append("列出的原選卡已無法在當次選單選取，請核對受影響的敘述。")
    if any(not row["selectable"] for row in missing):
        advice.append("不在選單的卡無法明選，請重新核對該項陳述的依據。")
    if excess:
        advice.append("保留全部原選卡再加入所引欄位會超過名額。請自行換卡或修訂無法支持的陳述。")
    elif available_missing:
        advice.append(
            "剩餘名額容得下列出的可選卡。請核對組別、統計量、方向與單位，再決定是否選入。"
        )
    if kept:
        advice.append("未改句仍使用列出的選卡，請核對調整後這些句子是否都有可用依據。")
    return {
        "prior_attempt": previous["attempt"],
        "prior_author_source_sha256": source_hash,
        "editable_sentence": target,
        "max_items": limit,
        "selected": list(selected),
        "previously_selected_unavailable": unavailable,
        "remaining_slots": max(0, limit - len(still_available)),
        "missing": missing,
        "excess_if_added": excess,
        "selected_in_unchanged_sentences": sorted(kept),
        "guidance": "".join(advice),
    }


def numeric_repair_evidence(diagnostic, author, sentence, evidence):
    if diagnostic["issue"] not in {
        "UNBOUND_AUTHOR_NUMBER",
        "INLINE_CARD_NOT_SELECTED",
        "NUMERIC_CITATION_CONTEXT_MISMATCH",
    }:
        return {}
    start, end = diagnostic.get("start"), diagnostic.get("end")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(author):
        return {}
    numeric = diagnostic.get("numeric")
    ranked = []
    for ref, card in evidence.items():
        metric = METRICS.get(card["statistic"])
        named = bool(metric and re.search(metric, sentence, re.I))
        same_value = bool(numeric and matches_authored_number(card["value"], numeric))
        if not (named or same_value or ref == diagnostic.get("reference")):
            continue
        group = card.get("group")
        score = (
            4 * named
            + 3 * bool(group and str(group) + "組" in sentence)
            + 2 * same_value
            + int(card["unit"] in sentence)
        )
        ranked.append((score, {"id": ref, **card}))
    ranked.sort(key=lambda pair: -pair[0])
    return {
        "author_span": {"start": start, "end": end, "quote": author[start:end]},
        "evidence_candidates": [card for _, card in ranked[:3]],
        "selection_guidance": "這些是本段可選欄位。核對指標、組別、方向、單位與原值，自行決定是否明選該卡並保留可核數值，或以 {{R卡號}} 引用。無合適證據時刪除該數值或改寫。",
    }


def clean_text(text):
    return re.sub(r"\{\{[^{}]*\}\}|https?://\S+|[^\w\u3400-\u9fff]", "", text).casefold()


def prose_measurements(text):
    han = re.findall(r"[\u3400-\u9fff]", clean_text(text))
    return {
        "codepoints": len(text),
        "minimum": MIN_PROSE_LENGTH,
        "maximum": MAX_PROSE_LENGTH,
        "han": len(han),
        "minimum_han": MIN_HAN,
        "distinct_han": len(set(han)),
        "minimum_distinct_han": MIN_DISTINCT_HAN,
    }


def length_target(previous, sentences, default, fixed, attempt, *, sentence_recovery=False):
    """Budget the selected sentence slot. Whole prose is allowed on attempts 1 and 4."""
    measured = prose_measurements(previous["author_source"])
    written = [j for j, s in enumerate(sentences) if re.search(r"\w", s)]
    # Try the original slot first. A scientific finding with a locator keeps its slot.
    indices = [default] if fixed else list(dict.fromkeys([default, *written]))
    # Preserve codepoint offsets while excluding the same source tokens as clean_text.
    raw = previous["author_source"]
    visible = re.sub(r"\{\{[^{}]*\}\}|https?://\S+", lambda m: " " * len(m[0]), raw)
    counts = Counter(re.findall(r"[\u3400-\u9fff]", visible))
    slots = []
    offset = 0
    for sentence in sentences:
        slots.append(
            Counter(re.findall(r"[\u3400-\u9fff]", visible[offset : offset + len(sentence)]))
        )
        offset += len(sentence)

    def bounds(i):
        return sentence_edit_limits(sentences, i) if sentence_recovery else None

    def capacity(i):
        limits = bounds(i)
        cap = limits["max_codepoints"] if limits else MAX_REPLACEMENT_LENGTH
        kept = measured["codepoints"] - len(sentences[i])
        low = max(0, MIN_PROSE_LENGTH - kept)
        high = min(cap, MAX_PROSE_LENGTH - kept)
        # Removing one of the last two written sentences would violate the sentence gate.
        punctuation = int(i < len(sentences) - 1)
        if limits and limits["minimum"] == 2:
            punctuation = 2
            low = max(low, 4)
        elif i in written and len(written) <= 2 or limits and limits["minimum"]:
            low = max(low, 1 + punctuation)
        removed = slots[i]
        fixed_han = measured["han"] - removed.total()
        fixed_distinct = measured["distinct_han"] - sum(n == counts[k] for k, n in removed.items())
        need_han = max(0, MIN_HAN - fixed_han)
        need_distinct = max(0, MIN_DISTINCT_HAN - fixed_distinct)
        needed = max(need_han, need_distinct)
        combined_low = max(low, needed + punctuation if needed else 0)
        return kept, low, high, combined_low, need_han, need_distinct

    sizes = {j: capacity(j) for j in indices}
    i = next((j for j, c in sizes.items() if c[3] <= c[2]), None)
    if i is None:
        # Choose the closest attainable local step without moving a scoped scientific finding.
        i = min(indices, key=lambda j: sizes[j][3] - sizes[j][2])
    kept, low, high, combined_low, need_han, need_distinct = sizes[i]
    feasible = low <= high
    limits = bounds(i)
    cap = limits["max_codepoints"] if limits else MAX_REPLACEMENT_LENGTH
    budget = {
        **measured,
        "retained_codepoints": kept,
        "old_sentence_codepoints": len(sentences[i]),
        "replacement_cap": cap,
        "one_edit_length_feasible": feasible,
        "han_and_length_capacity": combined_low <= high,
        "needed_han_in_replacement": need_han,
        "needed_han_distinct_from_retained": need_distinct,
        "remaining_attempts_after_this": MAX_PARAGRAPH_ATTEMPTS - attempt,
        "next_full_attempt": 4 if attempt < 4 else None,
    }
    if feasible:
        budget.update(min_replacement=low, max_replacement=high)
        instruction = (
            f"本次替換文字請用 {low}–{high} 個 Unicode 字元（含標點），完成後才在整段長度範圍內。"
        )
        if combined_low <= high:
            budget["minimum_with_han"] = combined_low
        else:
            instruction += " 此句的字元容量無法同時填補漢字缺口；須分次修訂。"
    else:
        shortest = 1 if i in written and len(written) <= 2 else 0
        # Every offered step shortens an overlong paragraph. Preserve at least one
        # substantive character when this slot is required to retain two sentences.
        nonfinal = i < len(sentences) - 1
        shortest += int(shortest > 0 and nonfinal)
        if limits and limits["minimum"]:
            shortest = 4 if limits["minimum"] == 2 else 1 + int(nonfinal)
        max_step = min(cap, len(sentences[i]) - 1)
        budget["minimum_remaining_excess"] = max(0, kept + shortest - MAX_PROSE_LENGTH)
        if shortest <= max_step:
            budget.update(min_step=shortest, max_step=max_step)
            instruction = f"單次替換無法進入整段範圍；本次可先縮為 {shortest}–{max_step} 字元，再依下次實測調整。"
        else:
            instruction = "保留其餘句後，此句沒有能縮短整段的合法長度；請先處理指定的內容問題。"
    if not budget["han_and_length_capacity"]:
        if attempt == MAX_PARAGRAPH_ATTEMPTS:
            instruction += "本段已到最後一次，剩餘步數無法完成這些修復。"
        elif attempt < 4:
            instruction += "第 4 稿可重新撰寫完整段落。"
    instruction += (
        f" 保留其他句共 {kept} 字元，目前整段 {measured['codepoints']}，須 {MIN_PROSE_LENGTH}–{MAX_PROSE_LENGTH}。"
        f" 正文中可計漢字 {measured['han']}/{MIN_HAN}，相異漢字 {measured['distinct_han']}/{MIN_DISTINCT_HAN}。"
        f" 此替換至少需含 {need_han} 個計入的漢字，並補 {need_distinct} 種保留句未用的不同漢字。"
        "用核准資料說明本段任務，重複填字不能補足相異漢字；字數合格後仍須通過內容審查。"
    )
    return i, budget, instruction


def citation_revisions(diagnostics, sentence=None):
    """Keep the next edit grounded in the first three distinct numeric or statistic citation spans."""
    result = []
    seen = set()
    for d in diagnostics:
        if not d.get("citation_checks") or (sentence is not None and d.get("sentence") != sentence):
            continue
        span = (d["start"], d["end"])
        if span in seen:
            continue
        seen.add(span)
        checks = sorted(d["citation_checks"], key=lambda item: item["condition"] == "value")
        result.append(
            {
                **{k: d[k] for k in ("sentence", "start", "end", "numeric", "repair") if k in d},
                "citation_checks": checks[:3],
                **({"other_candidate_count": len(checks) - 3} if len(checks) > 3 else {}),
            }
        )
        if len(result) == 3:
            break
    return result


def target_sentence(previous, *, evidence=None, length_attempt=None, sentence_recovery=False):
    sentences = sentence_slices(previous["author_source"])
    diagnostics = previous["result"]["diagnostics"]
    length_diagnostics = [d for d in diagnostics if d["issue"] in LENGTH_ISSUES]
    length = length_attempt is not None and bool(length_diagnostics)
    specific = []
    if length:
        specific = [
            d
            for d in diagnostics
            if d["issue"] not in LENGTH_ISSUES | {"UNCHANGED_FAILED_CANDIDATE"}
        ]
        diagnostics = specific or sorted(
            length_diagnostics, key=lambda d: d["issue"] != "PARAGRAPH_LENGTH_SCOPE"
        )
    for d in diagnostics:
        i = d.get("sentence")
        if type(i) is not int:
            quote = d.get("quote")
            i = next(
                (
                    j
                    for j, s in enumerate(sentences)
                    if isinstance(quote, str) and quote and quote in s
                ),
                None,
            )
        if type(i) is int and 0 <= i < len(sentences):
            break
    else:
        # Missing evidence/insufficient prose can legitimately require adding a sentence.
        i = next((j for j in reversed(range(len(sentences))) if sentences[j].strip()), 0)
        d = diagnostics[0]
    extra = {}
    repair = d.get("repair", d["issue"])
    if length:
        i, budget, instruction = length_target(
            previous,
            sentences,
            i,
            bool(specific),
            length_attempt,
            sentence_recovery=sentence_recovery,
        )
        extra = {"length_feedback": budget}
        repair = (repair + " " if specific else "") + instruction
    if sentence_recovery:
        extra["sentence_limits"] = sentence_edit_limits(sentences, i)
    if hints := citation_revisions(previous["result"]["diagnostics"], i):
        extra["citation_feedback"] = hints
    raw = sentences[i]
    return {
        "sentence": i,
        "issue": d["issue"],
        "previous_text": raw,
        "source_sha256": sha256(raw.encode()).hexdigest(),
        "mode": "replace_sentence",
        "repair": repair,
        **extra,
        **numeric_repair_evidence(d, previous["author_source"], raw, evidence or {}),
        **({k: d[k] for k in ("claim", "basis")} if "claim" in d and "basis" in d else {}),
    }


def verify_sentence_reviews(value, indices):
    """Replay the ordered prefix of an independent review, ending at its first finding."""
    reviews = value["sentence_reviews"]
    if not isinstance(reviews, list) or not 1 <= len(reviews) <= len(indices):
        raise ValueError("EXTERNAL_SENTENCE_COVERAGE")
    for position, record in enumerate(reviews):
        index = indices[position]
        if (
            not isinstance(record, dict)
            or set(record) != {"sentence", "reviewer_response", "reviewer_response_sha256"}
            or type(record["sentence"]) is not int
            or record["sentence"] != index
            or not isinstance(record["reviewer_response"], str)
            or sha256(record["reviewer_response"].encode()).hexdigest()
            != record["reviewer_response_sha256"]
        ):
            raise ValueError("EXTERNAL_SENTENCE_RECEIPT")
        try:
            reply = json.loads(record["reviewer_response"])
        except ValueError as exc:
            raise ValueError("EXTERNAL_SENTENCE_RESPONSE") from exc
        if (
            not isinstance(reply, dict)
            or set(reply) != {"findings"}
            or not isinstance(reply["findings"], list)
        ):
            raise ValueError("EXTERNAL_SENTENCE_RESPONSE")
        findings = reply["findings"]
        if any(
            not isinstance(f, dict) or type(f.get("sentence")) is not int or f["sentence"] != index
            for f in findings
        ):
            raise ValueError("EXTERNAL_SENTENCE_FINDING_INDEX")
        if findings and position != len(reviews) - 1:
            raise ValueError("EXTERNAL_SENTENCE_AFTER_VETO")
    if reviews[-1]["reviewer_response"] != value["reviewer_response"] or (
        value["verdict"] == "accept" and len(reviews) != len(indices)
    ):
        raise ValueError("EXTERNAL_SENTENCE_COVERAGE")


def validate_external(value, source, response, author, *, draft=None):
    """Verify the actual referee reply hash, its author binding and each quoted location."""
    if not isinstance(value, dict):
        raise ValueError("INVALID_EXTERNAL_REVIEW")
    exact = {
        "verdict",
        "reviewer",
        "source_sha256",
        "response_sha256",
        "author_source_sha256",
        "reviewer_response_sha256",
        "reviewer_response",
        "diagnostics",
    }
    sentences = sentence_slices(author)
    indices = [i for i, s in enumerate(sentences) if s.strip()]
    sliced = draft and draft.get("editorial_slices_version") == 1 and 2 <= len(indices) <= 4
    if sliced:
        exact.add("sentence_reviews")

    def h(t):
        return sha256(t.encode()).hexdigest()

    if (
        set(value) != exact
        or value["verdict"] not in ("accept", "repair")
        or not isinstance(value["reviewer"], str)
        or not value["reviewer"].strip()
        or value["source_sha256"] != source
        or value["response_sha256"] != h(response)
        or value["author_source_sha256"] != h(author)
        or not isinstance(value["reviewer_response"], str)
        or h(value["reviewer_response"]) != value["reviewer_response_sha256"]
    ):
        raise ValueError("EXTERNAL_REVIEW_IDENTITY_MISMATCH")
    try:
        raw = json.loads(value["reviewer_response"])
    except ValueError as ex:
        raise ValueError("INVALID_EXTERNAL_REVIEW_JSON") from ex
    if (
        not isinstance(raw, dict)
        or set(raw) != {"findings"}
        or not isinstance(raw["findings"], list)
        or ("repair" if raw["findings"] else "accept") != value["verdict"]
    ):
        raise ValueError("EXTERNAL_VERDICT_MISMATCH")
    issues = value["diagnostics"]
    if (
        not isinstance(issues, list)
        or len(issues) > 20
        or bool(issues) != (value["verdict"] == "repair")
    ):
        raise ValueError("EXTERNAL_REVIEW_DIAGNOSTICS_MISMATCH")
    if sliced:
        verify_sentence_reviews(value, indices)
    if len(issues) != len(raw["findings"]):
        raise ValueError("EXTERNAL_REVIEW_DIAGNOSTICS_MISMATCH")
    for d, f in zip(issues, raw["findings"], strict=True):
        if (
            not isinstance(d, dict)
            or set(d) != {"issue", "quote", "repair"}
            or any(not isinstance(v, str) or not v.strip() for v in d.values())
            or d["quote"] not in author
        ):
            raise ValueError("EXTERNAL_QUOTE_NOT_IN_AUTHOR_SOURCE")
        if (
            not isinstance(f, dict)
            or set(f)
            not in (
                {"sentence", "issue", "reason"},
                {"sentence", "issue", "reason", "claim", "basis"},
            )
            or type(f["sentence"]) is not int
            or not 0 <= f["sentence"] < len(sentences)
            or d["quote"] not in sentences[f["sentence"]]
            or d["issue"] != f["issue"]
        ):
            raise ValueError("EXTERNAL_FINDING_QUOTE_MISMATCH")
        if d["repair"] != f["reason"]:
            raise ValueError("EXTERNAL_FINDING_REASON_MISMATCH")
        if "claim" in f:
            claim, basis = f["claim"], f["basis"]
            if d["quote"] != sentences[f["sentence"]]:
                raise ValueError("EXTERNAL_FINDING_QUOTE_MISMATCH")
            legal = set(draft.get("editor_evidence", {})) if draft else set()
            if draft:
                legal.update(
                    "scope." + k
                    for k, v in EDITORIAL_SCOPE.items()
                    if v in draft.get("source_scope", {})
                )
            if (
                not isinstance(claim, str)
                or not claim.strip()
                or claim not in sentences[f["sentence"]]
                or claim not in d["quote"]
            ):
                raise ValueError("EXTERNAL_CLAIM_NOT_IN_SENTENCE")
            if not isinstance(basis, str) or basis not in legal:
                raise ValueError("EXTERNAL_BASIS_OUTSIDE_DRAFT")
    return [
        {
            "issue": "EXTERNAL_SCIENTIFIC_REVIEW",
            "finding": d["issue"],
            "quote": d["quote"],
            "repair": d["repair"],
            "sentence": f["sentence"],
            **({k: f[k] for k in ("claim", "basis")} if "claim" in f else {}),
        }
        for d, f in zip(issues, raw["findings"], strict=True)
    ]
