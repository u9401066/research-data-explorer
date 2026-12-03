"""Parse authored measurements without treating ordinary Chinese classifiers as results."""

import re

DIGITS = dict(zip("零一二三四五六七八九", "0123456789", strict=True))
SMALL = {"十": 10, "百": 100, "千": 1000}
BIG = {"萬": 10000, "億": 100000000}
FOLD = str.maketrans(
    dict(
        zip(
            "０１２３４５６７８９．＋－−％〇○兩两壹貳贰參叁肆伍陸陆柒捌玖拾佰仟万亿点负",
            "0123456789.+--%零零二二一二二三三四五六六七八九十百千萬億點負",
            strict=True,
        )
    )
)
QUANTITY = re.compile(
    r"[正負+\-]?[0-9零一二三四五六七八九十百千萬億]+(?:[.點][0-9零一二三四五六七八九]+)?"
)
STAT = r"平均(?:數|值)?|均值|中位(?:數|值)?|最[大小]值|標準差|四分位(?:距|數)|[Qq][123]|\b(?:sd|iqr)\b|(?:完整|缺測|缺失|有效|總)(?:列數|筆數|比率|率|數|百分比)"


# Quoted category codes are source identifiers. Restrict this exception to
# an explicit assignment or enumeration in which every token is individually quoted.
QUOTED_CODE = re.compile(
    r"""「([^「」\n]+)」|『([^『』\n]+)』|“([^“”\n]+)”|"([^"\n]+)"|'([^'\n]+)'"""
)
CODE_SEPARATOR = re.compile(r"\s*(?:、|，|,|與|和|及|或|\band\b|\bor\b)\s*", re.I)


def quoted_level_spans(text, group_column, levels):
    allowed = {str(level) for level in levels if re.search(r"\d", str(level))}
    if not allowed:
        return []
    intro = re.compile(
        r"(?:組別|分組代碼|類別(?:代碼)?|(?<![A-Za-z0-9_])(?:groups?|group\s+(?:codes|levels)|"
        + re.escape(group_column)
        + r")(?![A-Za-z0-9_]))\s*(?:分別為|為|是|包括|包含|[:：=]|\bare\b|\bis\b)\s*",
        re.I,
    )
    spans = []
    for header in intro.finditer(text):
        if COUNT_PREFIX.search(text[: header.start()]):
            continue
        found = []
        token = QUOTED_CODE.match(text, header.end())
        while token:
            value = next(v for v in token.groups() if v is not None)
            if value in allowed:
                found.append({"start": token.start() + 1, "end": token.end() - 1, "label": value})
            end = token.end()
            sep = CODE_SEPARATOR.match(text, end)
            token = QUOTED_CODE.match(text, sep.end()) if sep else None
        # A unit, arithmetic sign, or adjoining word after the quoted number
        # can turn it into a measurement. Leave those cases to the numeric gate.
        if found and LIST_END.match(text, end):
            spans.extend(found)
    return spans


CODE_NUMBER = r"[+-]?\d+(?:\.\d+)?"
CODE_LIST = re.compile(
    rf"{CODE_NUMBER}(?:\s*(?:與|和|及|或|、|,|\band\b|\bor\b)\s*{CODE_NUMBER})+", re.I
)
LIST_END = re.compile(r"\s*(?:[。；;，,、）；)\]\n!?！？]|$|\.(?!\d))")
COUNT_PREFIX = re.compile(r"(?:總計?|共有|合計|(?:number|count|total)\s+of)\s*$", re.I)


def declared_identifier_spans(text, approved):
    """Bind an unquoted code list or a named quantile type to the sealed source scope."""
    levels = {str(value) for value in approved["observed_group_levels"]}
    column = re.escape(approved["group_column"])
    headers = re.compile(
        r"(?:類別|組別|分組|組|(?<![A-Za-z0-9_])(?:groups?|"
        + column
        + r")(?![A-Za-z0-9_]))\s*(?:為|是|[:：=]|\bare\b)?\s*",
        re.I,
    )
    spans = []
    for header in headers.finditer(text):
        group_list = CODE_LIST.match(text, header.end())
        if (
            not group_list
            or COUNT_PREFIX.search(text[: header.start()])
            or not LIST_END.match(text, group_list.end())
        ):
            continue
        for number in re.finditer(CODE_NUMBER, group_list.group()):
            if number.group() in levels:
                spans.append(
                    {
                        "start": group_list.start() + number.start(),
                        "end": group_list.start() + number.end(),
                        "label": number.group(),
                        "basis": "observed_group_levels",
                    }
                )
    method = approved.get("method_definitions", {}).get("quantiles", {}).get("method", "")
    types = set(re.findall(r"\btype\s+(\d+)\b", method, re.I))
    for item in re.finditer(r"[（(]\s*type\s+(\d+)\s*[)）]", text, re.I):
        clause = re.split(r"[。；;，,\n!?！？]", text[: item.start()])[-1]
        quantile = r"分位(?:數|點|距)|\b(?:quantiles?|percentiles?)\b"
        method_end = rf"(?:{quantile}|線性(?:內插|插值)|linear interpolation)\s*$"
        if (
            item[1] in types
            and re.search(quantile, clause, re.I)
            and re.search(method_end, clause, re.I)
        ):
            spans.append(
                {
                    "start": item.start(1),
                    "end": item.end(1),
                    "label": item[1],
                    "basis": "method_definitions.quantiles.method",
                }
            )
    return spans


def decimal_text(word):
    sign = "-" if word[:1] in ("-", "負") else ""
    body = word.lstrip("正負+-").replace("點", ".")
    whole, _, fraction = body.partition(".")
    if not any(c in SMALL or c in BIG for c in whole):
        integer = "".join(DIGITS.get(c, c) for c in whole).lstrip("0") or "0"
    else:
        total = part = 0
        digit = None
        for c in whole:
            if c in SMALL:
                part += (1 if digit is None else digit) * SMALL[c]
                digit = None
            elif c in BIG:
                total += (part + (digit or 0)) * BIG[c]
                part = 0
                digit = None
            else:
                digit = (
                    int(DIGITS.get(c, c)) if digit is None else digit * 10 + int(DIGITS.get(c, c))
                )
        integer = total + part + (digit or 0)
    digits = "".join(DIGITS.get(c, c) for c in fraction)
    return sign + str(integer) + ("." + digits if digits else "")


def quantities(raw, masked, scope):
    # Each normalized character occupies the same code-point position as the original.
    text = masked.translate(FOLD)
    out = []
    for m in QUANTITY.finditer(text):
        before = text[: m.start()]
        after = text[m.end() :]
        cn = re.search(r"[正負零一二三四五六七八九十百千萬億點]", m.group())
        percent = bool(re.search(r"百分之$", before))
        if cn:
            if (
                before.endswith("第")
                or re.match(r"分位|組|群|類|分之", after)
                or re.search(r"(?:分組|組別)(?:為|是)?$", before)
            ):
                continue
            clause = re.split(r"[。；;，,\n]", before)[-1]
            metric = re.search(STAT, clause, re.I)
            plain_unit = re.match(r"\s*(?:" + re.escape(scope["unit"]) + r"|%)", after)
            if (
                m.group() == "一"
                and re.search(r"一(?:眼|人|列|筆|次)$", before)
                and re.match(r"眼|人|列|筆|次", after)
            ):
                continue
            if not (
                percent
                or plain_unit
                or (metric and "點" in m.group())
                or (metric and re.search(r"(?:為|達|計|等於|約|是)\s*$", clause))
            ):
                continue
            if re.match(r"個|項|種|方面|眼一人|人一眼|眼每人", after) and not plain_unit:
                continue
        if len(m.group()) > 100:
            # The native statistics are finite machine scalars. Keep malformed output
            # as a reviewable author error without converting an arbitrary-size integer.
            out.append(
                {
                    "issue": "UNBOUND_AUTHOR_NUMBER",
                    "start": m.start(),
                    "end": m.end(),
                    "quote": raw[m.start() : m.end()],
                    "unrepresentable": True,
                }
            )
            continue
        number = decimal_text(m.group())
        out.append(
            {
                "issue": "UNBOUND_AUTHOR_NUMBER",
                "start": m.start(),
                "end": m.end(),
                "quote": raw[m.start() : m.end()],
                "numeric": number,
                **({"implicit_percent": True} if percent else {}),
            }
        )
    return out
