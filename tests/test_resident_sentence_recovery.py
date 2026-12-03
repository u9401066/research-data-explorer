"""Check that the paragraph minimum stays reachable without changing another author slice."""

import json
import re

import pytest

from rde.interface.mcp import resident_protocol_v3 as v3
from rde.interface.mcp.resident_reasoning import sentence_slices


def draft(source, index=0):
    parts = sentence_slices(source)
    limits = v3.sentence_edit_limits(parts, index)
    schema = v3.presentation_schema(
        {}, {}, False, index, require_boundary=index < len(parts) - 1, limits=limits
    )
    return {
        "mode": "sentence_edit",
        "editorial_basis_version": 1,
        "sentence_recovery_version": 1,
        "edit_boundary_version": 1,
        "sentences": parts,
        "repair_target": {"sentence": index, "sentence_limits": limits},
        "editor_evidence": {},
        "source_dictionary": {},
        "response_schema": schema,
    }


def apply(contract, text):
    i = contract["repair_target"]["sentence"]
    raw = json.dumps(
        {**v3.empty_presentation(), "edits": [{"sentence": i, "text": text}]}, ensure_ascii=False
    )
    return v3.parse_author(raw, contract)[0]


@pytest.mark.parametrize("base", ["", "。", "尚待補寫。"])
def test_one_slot_recovers_two_sentences_with_the_original_paragraph_budget(base):
    contract = draft(base)
    two = "甲" * 114 + "。" + "乙" * 114 + "。"
    rule = contract["response_schema"]["properties"]["edits"]["items"]["properties"]["text"]
    assert rule["maxLength"] == len(two) == 230 and re.fullmatch(rule["pattern"], two)
    assert apply(contract, two) == two
    for text in (
        "",
        "單句。",
        "。第二。",
        "第一。！",
        "一。二",
        "一。二。三。",
        "一。\n二。",
        "字" + two,
    ):
        with pytest.raises(ValueError, match="INVALID_"):
            apply(contract, text)


@pytest.mark.parametrize("text", ["", "。", "？", "　", "🎈。"])
def test_final_two_substantive_sentences_survive_an_invalid_deletion(text):
    contract = draft("第一句。 第二句。")
    with pytest.raises(ValueError, match="INVALID_SENTENCE_COUNT_EDIT"):
        apply(contract, text)
    assert apply(contract, "新句！") == "新句！ 第二句。"
    assert contract["sentences"] == ["第一句。", " 第二句。"]


def test_an_edit_keeps_or_removes_only_its_target():
    three = draft("前句。 目標句！ 尾句。", 1)
    assert apply(three, "") == "前句。 尾句。"
    with pytest.raises(ValueError):
        apply(three, "新句。又一句。")
    punctuation = draft("？ 留存句。")
    assert apply(punctuation, "另一句。") == "另一句。 留存句。"
    with pytest.raises(ValueError):
        apply(punctuation, "")
    split = draft("一個句位。！？")
    assert apply(split, "盤點紀錄。讀者核對。") == "盤點紀錄。讀者核對。！？"
    split["repair_target"]["sentence_limits"]["maximum"] = 3
    with pytest.raises(ValueError, match="INVALID_REPAIR_CONTRACT"):
        apply(split, "盤點紀錄。讀者核對。")


def test_length_hint_uses_the_measured_capacity_and_remaining_attempts():
    base = "一個句位。"
    previous = {
        "author_source": base,
        "result": {
            "diagnostics": [
                {"issue": "PARAGRAPH_SENTENCE_SCOPE", "sentence": 0, "quote": base},
                {"issue": "PARAGRAPH_LENGTH_SCOPE"},
            ]
        },
    }
    fix = v3.target_sentence(previous, length_attempt=12, sentence_recovery=True)
    assert fix["source_sha256"] == v3.sha256(base.encode()).hexdigest()
    assert fix["sentence_limits"] == {
        "base_written": 1,
        "retained_written": 0,
        "minimum": 2,
        "maximum": 2,
        "max_codepoints": 230,
    }
    assert (
        fix["length_feedback"]["replacement_cap"]
        == fix["length_feedback"]["max_replacement"]
        == 230
    )
    assert fix["length_feedback"]["remaining_attempts_after_this"] == 0
    original = v3.target_sentence(previous, length_attempt=12)
    assert (
        "sentence_limits" not in original and original["length_feedback"]["replacement_cap"] == 120
    )
