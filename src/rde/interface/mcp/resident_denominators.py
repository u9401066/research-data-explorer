"""Optional read-only adjudication of explicit denominator roles in authored Chinese prose."""

from hashlib import sha256
import re

from rde.interface.mcp.resident_reasoning import sentence_slices


SCREEN = re.compile(r"分母|至少|最少|除以|自由度|n\s*[-−－]\s*1", re.I)
SCOPE_AMBIGUITY = re.compile(
    r"未必|尚未|不能|無法|無從|並非|不宜|不應|不是|不可|並不|不等於|並未|是否|假如|假設|如果|若|例如|引述|「|『|[?？]"
)
METHODS = {
    "mean": ("group_estimates", r"平均(?:數|值)?|均值", 1),
    "median": ("distribution", r"中位(?:數|值)", 1),
    "sd": ("group_spread", r"(?:樣本)?標準差|\bSD\b", 2),
}
MINIMUM = re.compile(
    r"(?:至少|最少)(?:需(?:要)?|必須|應有|須有|有)?\s*([1-9]\d*|[一二兩三四五六七八九十])\s*(?:筆|個|次|項|份)"
)
ALL_CALCULATIONS = re.compile(
    r"(?:同一(?:個)?|此|該|這個)?分母(?:可|能|均|都|直接|適用於|應用於|用於|套用於|沿用於|用在|作為)*"
    r"(?:所有|全部|一切)(?:的)?(?:計算|統計量|統計指標)"
    r"|(?:所有|全部|一切)(?:的)?(?:計算|統計量|統計指標)(?:均|都|可|能|直接)*(?:(?:共用|共享)(?:同一)?|沿用同一|使用同一)(?:個)?分母"
)


def observations_as_facts(receipts):
    """Select native cells and their original artifact locators from verified observations."""
    facts = []
    for action, receipt in receipts.items():
        observation, ref = receipt["observation"], receipt["observation_receipt"]
        if not all(
            isinstance(ref.get(k), str) and re.fullmatch("[0-9a-f]{64}", ref[k])
            for k in ("artifact_id", "sha256")
        ):
            raise ValueError("UNVERIFIED_DENOMINATOR_RECEIPT")
        rows = observation.get("groups", [])
        if action == "data_quality":
            rows = [observation]
        for i, row in enumerate(rows):
            for field in ("rows", "complete", "observed", "mean", "median", "sd"):
                if field not in row:
                    continue
                group = None if action == "data_quality" else row["group"]
                prefix = (
                    "/payload/observation" if group is None else f"/payload/observation/groups/{i}"
                )
                facts.append(
                    {
                        "action": action,
                        "field": field,
                        "group": group,
                        "value": row[field],
                        "artifact_id": ref["artifact_id"],
                        "sha256": ref["sha256"],
                        "pointer": f"{prefix}/{field}",
                    }
                )
    return facts


def _locator(fact):
    return {
        key: fact[key] for key in ("action", "field", "group", "artifact_id", "sha256", "pointer")
    }


def _assess(sentence, facts):
    if SCOPE_AMBIGUITY.search(sentence):
        return "indeterminate", "QUALIFIED_OR_QUOTED", []
    if ALL_CALCULATIONS.search(sentence):
        if re.search(r"(僅|只|限於|限在|特指|同組內|這兩項|上述兩項)", sentence):
            return "indeterminate", "RESTRICTED_DENOMINATOR_SCOPE", []
        sample_sizes = {}
        for fact in facts:
            action = fact["action"]
            if fact["field"] != "observed" or type(fact["value"]) is not int:
                continue
            n = fact["value"]
            if action == "group_estimates" and n >= 1:
                sample_sizes.setdefault(n, fact)
            if action == "group_spread" and n >= 2:
                sample_sizes.setdefault(n - 1, fact)
        if len(sample_sizes) >= 2 and any(f["action"] == "data_quality" for f in facts):
            return "contradicted", "SHARED_DIVISOR_CONTRADICTED", list(sample_sizes.values())[:2]
        return "indeterminate", "DISTINCT_DIVISORS_NOT_ESTABLISHED", []
    minimum = MINIMUM.search(sentence)
    if minimum:
        before, after = sentence[: minimum.start()], sentence[minimum.end() :]
        subjects = re.split(r"[，,；;]|然而|但|而", before)[-1]
        selected = [m for m, (_, name, _) in METHODS.items() if re.search(name, subjects, re.I)]
        necessary = re.search(
            r"(?:必須|需要|須有|要求|最低|最小)", subjects + minimum.group()
        ) or re.search(r"(?:方|才)(?:能|可|得)(?:被)?計算|方可估計", after)
        if (
            not selected
            or not necessary
            or not re.search(r"計算|估計", before + after)
            or re.search(r"報告|揭露|發布|呈現門檻", subjects + after)
        ):
            return "indeterminate", "MINIMUM_SCOPE_UNRESOLVED", []
        raw = minimum[1]
        count = (
            int(raw) if raw.isdecimal() else "〇一二三四五六七八九十".index(raw.replace("兩", "二"))
        )
        sources = []
        differences = []
        for method in selected:
            action, _, expected = METHODS[method]
            fact = next((f for f in facts if f["action"] == action and f["field"] == method), None)
            if fact is None:
                return "indeterminate", "METHOD_NOT_OBSERVED", []
            sources.append(fact)
            differences.append(count != expected)
        return (
            ("contradicted", "MINIMUM_COUNT_CONTRADICTED", sources)
            if any(differences)
            else ("supported", "MINIMUM_COUNT_CONFIRMED", sources)
        )
    # Character N in the quartile interpolation rank is not an SD divisor.
    for clause in re.split(r"[，,；;]", sentence):
        if not re.search(METHODS["sd"][1], clause, re.I):
            continue
        token = r"[$（(]?\s*n\s*(?:[-−－]\s*1)?(?!\s*[-−－+*/\dA-Za-z])\s*[$）)]?"
        formula = re.search(
            rf"(?:分母(?:為|是|取|採用)|除以)\s*({token})"
            rf"|(?:利用|使用|採用|以|用|採)\s*({token})\s*(?:作為|為)?\s*分母",
            clause,
            re.I,
        )
        if not formula:
            continue
        sample = next(
            (f for f in facts if f["action"] == "group_spread" and f["field"] == "sd"), None
        )
        if sample is None:
            return "indeterminate", "METHOD_NOT_OBSERVED", []
        return (
            ("supported", "SAMPLE_DIVISOR_CONFIRMED", [sample])
            if re.search(r"[-−－]\s*1", formula.group())
            else ("contradicted", "SAMPLE_DIVISOR_CONTRADICTED", [sample])
        )
    return "indeterminate", "RELATION_UNRESOLVED", []


def audit_denominator_roles(author, facts):
    """Return reader-side decisions only, preserving original Unicode sentence spans."""
    results = []
    facts = sorted(facts, key=lambda f: (f["action"], f["pointer"]))
    sentences = sentence_slices(author)
    start = 0
    for index, sentence in enumerate(sentences):
        end = start + len(sentence)
        if SCREEN.search(sentence):
            verdict, code, cells = _assess(sentence, facts)
            results.append(
                {
                    "sentence": index,
                    "start": start,
                    "end": end,
                    "quote": sentence,
                    "sentence_sha256": sha256(sentence.encode()).hexdigest(),
                    "verdict": verdict,
                    "code": code,
                    "locators": [_locator(f) for f in cells],
                }
            )
        start = end
    return {
        "schema": "rde-denominator-shadow-v1",
        "mode": "shadow",
        "author_sha256": sha256(author.encode()).hexdigest(),
        "total_sentences": len(sentences),
        "screened_sentences": len(results),
        "claims": results,
    }
