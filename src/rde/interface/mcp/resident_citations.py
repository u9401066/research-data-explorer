"""Validate author-specified numeric/reference pairs and verbatim public dictionary excerpts."""

from decimal import Decimal
import re

from rde.interface.mcp.resident_bindings import expand
from rde.interface.mcp.resident_claim_context import qualified_relation
from rde.interface.mcp.resident_tables import display_stat, summary_tables
from rde.interface.mcp.resident_numbers import FOLD


METRICS = {
    "rows": r"(?:全檔|全表|總|組內總)(?:樣本數|列數|筆數|記錄數|紀錄數)|總(?:共有|計|數)",
    "complete": r"完整(?:資料|紀錄|記錄|觀測|筆數|列數)|(?:資料|記錄)完整筆數",
    "observed": r"有效(?:觀測|測量|筆數)|非缺測(?:筆數|觀測)",
    "missing_group": r"缺(?:失|少)?(?:分組|組別)|分組缺失",
    "missing_measure": r"缺測量|測量缺(?:失|值)|量測缺(?:失|值)",
    "missing": r"缺(?:測|失|值)(?:資料)?(?:數量|筆數|數)",
    "missing_percent": r"缺(?:測|失|值)(?:百分比|率|比例)",
    "observed_percent": r"(?:有效|完整|觀測)(?:測量)?(?:百分比|率|比例)",
    "mean": r"平均(?:數|值)?(?!差)|均值(?!差)",
    "median": r"中位(?:數|值)(?!差)",
    "min": "最小值",
    "max": "最大值",
    "sd": r"標準差|\bSD\b",
    "iqr": r"四分位距|\bIQR\b",
    "q1": r"下四分位數|第一四分位數|(?<![A-Za-z0-9_])Q1(?![A-Za-z0-9_])",
    "q3": r"上四分位數|第三四分位數|(?<![A-Za-z0-9_])Q3(?![A-Za-z0-9_])",
    "mean_difference": r"(?:平均(?:數|值)?|均值)(?:之|的)?差",
    "median_difference": r"中位數(?:之|的)?差",
}
TOKEN = re.compile(r"\{\{R(\d+\.\d+)\}\}|\[R(\d+\.\d+)\]")


# A scalar placeholder substitutes one native field. This grammar only types a
# directly attached label. A list of operands or a qualified proposition needs review.
_INLINE_NAMES = {
    **METRICS,
    "mean_difference": r"(?:平均(?:數|值)?|均值)(?:之|的)?差(?:異|距|值)?|(?<![a-z])(?:mean difference|difference (?:in|of|between) (?:the )?means)(?![a-z0-9_])",
    "median_difference": r"中位(?:數|值)?(?:之|的)?差(?:異|距|值)?|(?<![a-z])(?:median difference|difference (?:in|of|between) (?:the )?medians)(?![a-z0-9_])",
    "mean": r"平均(?:數|值)?|均值|(?<![a-z])mean(?![a-z0-9_])",
    "median": r"中位(?:數|值)?|(?<![a-z])median(?![a-z0-9_])",
    "sd": r"(?:樣本)?標準差|(?<![a-z])(?:standard deviation|SD)(?![a-z])",
}
_INLINE_LABEL = re.compile(
    "(?:"
    + "|".join(f"(?P<{k}>{v})" for k, v in _INLINE_NAMES.items())
    + ")"
    + r"\s*(?:(?:約為|分別為|為|是|達|約|等於|is\b|was\b|equals\b)\s*)?"
    + r"(?:[:：=＝]\s*)?(?P<opening>[（(])?\s*$",
    re.I,
)
_NEXT_OPERAND = re.compile(
    r"^\s*[)）]?\s*(?:[，,、及與和＋+－−-]|以及|and\b|minus\b|versus\b|vs\.?)\s*[（(]?\s*\{\{R\d+\.\d+\}\}",
    re.I,
)


INLINE_REFERENCE = re.compile(r"\{\{(R\d+\.\d+)\}\}|\[(R\d+\.\d+)\]")


def attached_statistic(clause, following):
    match = _INLINE_LABEL.search(clause)
    if not match or _NEXT_OPERAND.match(following):
        return None
    opening = match["opening"]
    if opening and not following.lstrip().startswith({"(": ")", "（": "）"}[opening]):
        return None
    statistic = next(k for k in _INLINE_NAMES if match[k] is not None)
    start, end = match.span(statistic)
    prefix = clause[:start]
    if qualified_relation(clause, start, end) or re.search(
        r"(?:非|並非|而非|不同於|有別於|\bnot (?:an? |the )?|\brather than |\bof (?:the )?)\s*$",
        prefix,
        re.I,
    ):
        return None
    return statistic, start, end


def statistic_mismatch(raw, token, card, field, start, end):
    return {
        "issue": "CITATION_METRIC_MISMATCH",
        "start": start,
        "end": token.end(),
        "quote": raw[start : token.end()],
        "expected": card["label"],
        "repair": "核對這個統計名稱與所引卡的 statistic；若要引用組間差，請核對比較組及參照組。",
        "citation_checks": [
            {
                "reference": "R" + token.group(1),
                "condition": "statistic",
                "claimed_statistic": field,
                "statistic": card["statistic"],
                "label_span": [start, end],
                "token_span": [token.start(), token.end()],
                **{
                    k: card[k]
                    for k in ("group", "reference_group", "artifact_id", "sha256", "pointer")
                    if k in card
                },
            }
        ],
    }


def contrast_direction(clause, card):
    """Match the named subtraction or explicit reference role in an author's clause."""

    def named(level):
        level = re.escape(str(level))
        return rf"(?:(?<![A-Za-z0-9]){level}\s*(?:組|群)|(?:組別|組|group)\s*[=:：]?\s*{level}(?![A-Za-z0-9]))"

    def ordered(comparison, reference):
        return bool(
            re.search(
                comparison
                + r"\s*(?:扣除|減去?|[−－-]|相(?:較|對)(?:於)?|相對于|minus)\s*(?:參照|對照)?"
                + reference,
                clause,
                re.I,
            )
            or re.search(
                r"以\s*"
                + reference
                + r"\s*(?:作為|為|作)?\s*(?:參照|基準|對照)(?:組)?[^。；]{0,25}"
                + comparison,
                clause,
                re.I,
            )
        )

    comparison, reference = named(card["group"]), named(card["reference_group"])
    forward, backward = ordered(comparison, reference), ordered(reference, comparison)
    if forward != backward:
        return "comparison_minus_reference" if forward else "reference_minus_comparison"
    return (
        "ambiguous"
        if re.search(comparison, clause, re.I) or re.search(reference, clause, re.I)
        else "unspecified"
    )


def source_fields(scope):
    note = scope["source_note"]
    link = re.search(r"https?://[A-Za-z0-9._~:/?#@!$&'*+,;=%-]+", note)
    if not link:
        return {}
    url = link.group().rstrip(".,;")
    fields = {}
    excluded = re.sub(
        r"https?://[A-Za-z0-9._~:/?#@!$&'*+,;=%-]+", lambda m: "\n" * len(m.group()), note
    )
    for clause in re.finditer(r"[^。；;\n]+", excluded):
        quote = clause.group().strip(" ，,")
        if re.search(r"\d", quote) and len(quote) <= 420:
            start = note.index(quote, clause.start())
            fields["S" + str(len(fields) + 1)] = {
                "quote": quote,
                "url": url,
                "start": start,
                "end": start + len(quote),
            }
    return fields


def render(raw, cards, scope):
    fields = source_fields(scope)
    replacements = []

    def one(match):
        token = match.group()
        source = fields.get(token[2:-2])
        if source:
            value = "「" + source["quote"] + "」" + "（[來源字典](" + source["url"] + ")）"
        elif scope.get("manuscript_protocol") == "paragraph-v3" and token == "{{group_table}}":
            value = summary_tables(cards, scope)
        elif (
            scope.get("manuscript_protocol") == "paragraph-v3"
            and token[2:-2].startswith("R")
            and token[3:-2] in cards
        ):
            value = display_stat(cards[token[3:-2]]) + "[" + token[2:-2] + "]"
        else:
            value, changes = expand(token, cards, scope)
            if not changes:
                return token
        replacements.append(
            {"token": token, "rendered": value, "start": match.start(), "end": match.end()}
        )
        return value

    text = re.sub(r"\{\{(?:R\d+\.\d+|S\d+|group_table|source)\}\}", one, raw)
    return text, replacements


def matches_authored_number(actual, number):
    if type(actual) not in (int, float):
        return False
    source = Decimal(str(actual))
    authored = Decimal(number)
    if not source.is_finite() or not authored.is_finite():
        return False
    places = len(number.partition(".")[2])
    if places > 8:
        return source == authored
    return abs(source - authored) <= Decimal("0.5").scaleb(-places)


# Each failure describes the first unsatisfied condition for one selected card.
_CITATION_REPAIRS = {
    "unselected_inline": "把正文內的卡號列入本段 evidence_ids，或改用本段已選的合適卡號。",
    "no_selected_card": "從本段可用的原生欄位選擇支持該數值的卡，並在 evidence_ids 明列其 ID。",
    "unknown_or_nonnumeric_card": "選一張屬於本次原生觀測、含可核數值的卡。",
    "value": "核對原生卡的數值、捨入精度與數值前的正負號。",
    "statistic": "把該卡的統計量名稱寫在同一短句。",
    "multiple_statistics": "每個數值獨立寫清相符的統計量，並與其他統計量分開。",
    "groups": "在同一短句標明這張卡的組別；若是組間差，要寫出比較組減去參照組。",
    "dataset_scope": "在這個全資料統計值的同一短句標明計算範圍為全資料。",
    "contrast_direction": "在同一短句寫明卡中 comparison_group 減去 reference_group 的順序。",
    "unit": "在數值後標示原生卡所記錄的完整單位。",
    "extended_unit": "核對數值後完整的單位，尤其是分母、次方或量綱。",
    "ambiguous_cards": "同時有多張卡符合；明選一張能定位此數值的卡號。",
}


def _card_failure(card, number, clause, cards, scope, inline, tail, item):
    if not card or type(card.get("value")) not in (float, int):
        return {"condition": "unknown_or_nonnumeric_card"}
    if not matches_authored_number(card["value"], number):
        return {"condition": "value"}
    field = card["statistic"]
    if field not in METRICS or not re.search(METRICS[field], clause, re.I):
        return {"condition": "statistic", "statistic": field}
    present = {k for k, pattern in METRICS.items() if re.search(pattern, clause, re.I)}
    for stat in ("mean", "median"):
        if stat + "_difference" in present:
            present.discard(stat)
    if present != {field}:
        return {"condition": "multiple_statistics", "statistic": field, "detected": sorted(present)}
    if card.get("group") or not inline:
        groups = {
            str(c[k]) for c in cards.values() for k in ("group", "reference_group") if c.get(k)
        }
        mentioned = {
            g
            for g in groups
            if re.search(
                r"(?<![A-Za-z\d])"
                + re.escape(g)
                + r"\s*(?:組|群)|(?:組別|組|"
                + re.escape(scope["group"])
                + r")\s*[=:：]?\s*"
                + re.escape(g)
                + r"(?![A-Za-z\d])",
                clause,
                re.I,
            )
        }
        expected = {str(card[k]) for k in ("group", "reference_group") if card.get(k)}
        roles = {}
        if card.get("reference_group"):
            roles = {"comparison_group": card["group"], "reference_group": card["reference_group"]}
        if mentioned != expected:
            return {
                "condition": "groups",
                "expected_groups": sorted(expected),
                "detected_groups": sorted(mentioned),
                **roles,
            }
        if (
            not inline
            and not expected
            and not re.search(
                r"全檔|全表|整體|整份|全資料集|全部(?:紀錄|記錄|資料)|whole dataset|all rows",
                clause,
                re.I,
            )
        ):
            return {"condition": "dataset_scope"}
        if scope.get("manuscript_protocol") == "paragraph-v3" and roles:
            direction = contrast_direction(clause, card)
            if direction != "comparison_minus_reference":
                return {"condition": "contrast_direction", "detected": direction, **roles}
    unit = card["unit"]
    if unit == "%" and item.get("implicit_percent"):
        return None
    pattern = r"(?:筆|列|個|例|人|份)" if unit == "筆" else re.escape(unit)
    if unit == "筆" and scope.get("manuscript_protocol") == "paragraph-v3":
        pattern = r"(?:筆|列|條(?:紀錄|記錄)|rows?\b|records?\b)"
    match = re.match(r"\s*" + pattern, tail)
    if not match:
        return {"condition": "unit", "expected_unit": unit}
    if scope.get("manuscript_protocol") == "paragraph-v3" and re.match(
        r"\s*(?:[A-Za-z0-9µμ⁰¹²³⁴⁵⁶⁷⁸⁹₀-₉/%％／^⁄·×＊]|平方|立方)", tail[match.end() :]
    ):
        return {"condition": "extended_unit", "expected_unit": unit}
    return None


def _citation_feedback(checks):
    return {
        "citation_checks": checks,
        "repair": (
            "依此數值選擇一張可支持它的卡。各候選卡的首項不符處見 citation_checks。"
            if len(checks) > 1
            else ""
        )
        + " ".join(dict.fromkeys(_CITATION_REPAIRS[c["condition"]] for c in checks)),
    }


def numeric_links(raw, scope, cards, unchecked, *, selected_ids=None, explain=False):
    problems, links = [], []
    for item in unchecked:
        if item.get("unrepresentable"):
            problems.append(item)
            continue
        start, end = item["start"], item["end"]
        left = max(raw.rfind(ch, 0, start) for ch in "，,。；;\n") + 1
        stops = [i for c in "，,。；;\n" if (i := raw.find(c, end)) >= 0]
        right = min(stops, default=len(raw))
        clause = raw[left:right]
        clean = TOKEN.sub("", clause)
        inline = {m.group(1) or m.group(2) for m in TOKEN.finditer(clause)}
        selected = {ref[1:] for ref in (selected_ids or ())}
        tags = (inline if selected_ids is None else inline & selected) if inline else selected
        if not tags:
            problems.append(
                {
                    **item,
                    "quote": clause,
                    "repair": "在統計指標及組別旁選用一張相符的 {{R卡號}}；刪除未指向證據的數值。",
                    **(
                        _citation_feedback(
                            [
                                {
                                    "condition": "unselected_inline"
                                    if inline
                                    else "no_selected_card",
                                    "inline": ["R" + k for k in sorted(inline)[:3]],
                                    "selected": ["R" + k for k in sorted(selected)[:3]],
                                }
                            ]
                        )
                        if explain
                        else {}
                    ),
                }
            )
            continue
        number = item.get("numeric", item["quote"])
        tail = TOKEN.sub("", raw[end:right]).translate(FOLD)
        failures = {
            key: _card_failure(cards.get(key), number, clean, cards, scope, inline, tail, item)
            for key in sorted(tags)
        }
        valid = [key for key, failure in failures.items() if failure is None]
        if len(valid) == 1:
            key = valid[0]
            tag = re.search(r"\[R" + re.escape(key) + r"\]", raw[end:right])
            links.append(
                {
                    "start": start,
                    "end": end,
                    "quote": item["quote"],
                    "reference": "R" + valid[0],
                    "pointer": cards[valid[0]]["pointer"],
                    **(
                        {
                            "numeric": item["numeric"],
                            "match_method": "inline_reference" if inline else "selected_evidence",
                            "context_start": left,
                            "context_end": right,
                            "context_quote": clause,
                            **({"manual_tag_start": end + tag.start()} if tag else {}),
                        }
                        if "numeric" in item
                        else {}
                    ),
                }
            )
        else:
            problems.append(
                {
                    **item,
                    "issue": "NUMERIC_CITATION_CONTEXT_MISMATCH",
                    "quote": clause,
                    "selected": [
                        {
                            "reference": "R" + k,
                            "field": cards[k]["label"],
                            "value": cards[k]["value"],
                        }
                        for k in sorted(tags)
                        if k in cards
                    ],
                    "repair": "將數值、同一統計欄名、單位及組別和正確卡號放在同一短句；或只選欄位代碼以免重複。",
                    **(
                        _citation_feedback(
                            [
                                {"reference": "R" + key, "condition": "ambiguous_cards"}
                                for key in valid
                            ]
                            if valid
                            else [
                                {"reference": "R" + key, **failure}
                                for key, failure in failures.items()
                            ]
                        )
                        if explain
                        else {}
                    ),
                }
            )
    return problems, links
