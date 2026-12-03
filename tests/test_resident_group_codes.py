"""Source-bound group identifiers are not scalar study results."""

import pytest

from rde.interface.mcp.resident_numbers import quoted_level_spans
from rde.interface.mcp.resident_paragraphs import scope_numbers


@pytest.mark.parametrize(
    "sentence,levels,labels,unbound",
    [
        ('The number of groups is "12".', [12], [], ["12"]),
        ("總組別為「07」。", ["07"], [], ["7"]),
        ("倉儲資料的組別為「07」與「42」，平均值為42公分。", ["07", "42"], ["07", "42"], ["42"]),
        ("group codes are '12', '37' and '88'.", [12, 37, 88], ["12", "37", "88"], []),
        ("sensor = “12.5”或“14.0”。溫度為14.0度。", ["12.5", "14.0"], ["12.5", "14.0"], ["14.0"]),
        ("類別為「04」及「67」。", ["04", "68"], ["04"], ["67"]),
        ("組別為「07」與「42」。", ["7", "42"], ["42"], ["7"]),
        ("組別為「07」與「42」公分。", ["07", "42"], [], ["7", "42"]),
        ("平均值為「42」，總共有「07」筆。", ["07", "42"], [], ["42", "7"]),
        ("未觀測時，組別為「07」與「42」。", [], [], ["7", "42"]),
        ("分類欄名稱長度為「07」。", ["07"], [], ["7"]),
        ("組別為「07」。該組百分比為「07」%。", ["07"], ["07"], ["7"]),
    ],
)
def test_only_observed_quoted_codes_in_an_explicit_category_list(sentence, levels, labels, unbound):
    scope = {
        "group": "sensor",
        "measure": "depth",
        "unit": "公分",
        "source_note": "",
        "manuscript_protocol": "paragraph-v3",
    }
    spans = quoted_level_spans(sentence, scope["group"], levels)
    assert [sentence[s["start"] : s["end"]] for s in spans] == labels
    assert [s["label"] for s in spans] == labels
    assert [
        item["numeric"] for item in scope_numbers(sentence, scope, {}, dictionary_spans=spans)
    ] == unbound


def test_registered_code_attribution_remains_disabled_for_unversioned_analysis():
    text = "觀測組別為「11」與「13」，各組數量仍須核對。"
    scope = {
        "group": "category",
        "measure": "mass",
        "unit": "kg",
        "source_note": "",
        "manuscript_protocol": "paragraph-v3",
    }
    cards = {"a": {"group": "11"}, "b": {"group": "13"}}
    assert [n["numeric"] for n in scope_numbers(text, scope, cards)] == ["11", "13"]
    spans = quoted_level_spans(text, scope["group"], ["11", "13"])
    assert not scope_numbers(text, scope, cards, dictionary_spans=spans)
