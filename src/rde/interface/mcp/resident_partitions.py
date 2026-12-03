"""Ground explicit, counted group partitions in the observed grouping variable."""

from hashlib import sha256
import json
from pathlib import Path
import re


GRAMMAR = json.loads(Path(__file__).with_name("resident_partition_grammar.json").read_bytes())
DIGITS = "零一二三四五六七八九"


def _count(token):
    if token.isdecimal():
        significant = token.lstrip("0０")
        return int(significant or "0") if len(significant) <= 6 else None
    value = token.lower().replace("兩", "二")
    if value in GRAMMAR["english_counts"]:
        return GRAMMAR["english_counts"].index(value)
    if len(value) == 1 and value in DIGITS:
        return DIGITS.index(value)
    tens, sep, ones = value.partition("十")
    if (
        sep
        and (not tens or len(tens) == 1 and tens in DIGITS[1:])
        and (not ones or len(ones) == 1 and ones in DIGITS[1:])
    ):
        return (DIGITS.index(tens) if tens else 1) * 10 + (DIGITS.index(ones) if ones else 0)
    return None


def _span(text, start, end):
    return {"start": start, "end": end, "quote": text[start:end]}


def declarations(text, column):
    """Return original Unicode codepoint spans only for a named complete partition."""
    if not column:
        return []
    field = re.escape(column)
    alternatives = [
        re.escape(left) + field + re.escape(right)
        for left, right in (("「", "」"), ("『", "』"), ('"', '"'), ("'", "'"), (chr(96), chr(96)))
    ]
    alternatives.append(r"(?<![A-Za-z0-9_])" + field + r"(?![A-Za-z0-9_])")
    named = "(?P<column>" + "|".join(alternatives) + ")"
    number = GRAMMAR["number"]
    items = number + "(?:" + GRAMMAR["separator"] + number + ")+"
    rows = []
    for pattern in GRAMMAR["patterns"]:
        pattern = re.sub(r"\(\?<([a-z]+)>", r"(?P<\1>", pattern).format(
            field=named, items=items, count=GRAMMAR["count"]
        )
        for match in re.finditer(pattern, text, re.I):
            cited_column = match["column"]
            if cited_column != column and cited_column[1:-1] != column:
                continue
            before = re.split(r"[。；;，,！？!?\n]", text[: match.start()])[-1]
            if not re.match(GRAMMAR["after"], text[match.end() :]) or any(
                re.search(GRAMMAR[key], before, re.I) for key in ("hypothetical", "metric")
            ):
                continue
            labels = [
                _span(
                    text, match.start("items") + token.start(), match.start("items") + token.end()
                )
                for token in re.finditer(number, match["items"])
            ]
            rows.append(
                {
                    **_span(text, *match.span()),
                    "column": column,
                    "labels": labels,
                    "count": _span(text, *match.span("count")),
                }
            )
    return sorted(rows, key=lambda row: row["start"])


def verify_partitions(text, claims, groups, proof):
    """Prove the exact set and the stated count against one native group array."""
    levels = [str(row["group"]) for row in groups]
    result = []
    for claim in claims:
        values = [label["quote"] for label in claim["labels"]]
        verified = len(values) == len(set(values)) == len(levels) == _count(
            claim["count"]["quote"]
        ) and set(values) == set(levels)
        result.append(
            {
                **claim,
                **proof,
                "author_source_sha256": sha256(text.encode()).hexdigest(),
                "status": "verified" if verified else "mismatch",
            }
        )
    return result
