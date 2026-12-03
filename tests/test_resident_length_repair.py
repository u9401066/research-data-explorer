from hashlib import sha256
from types import SimpleNamespace

from rde.interface.mcp.resident_paragraphs import check_paragraph
from rde.interface.mcp.resident_protocol_v3 import prose_measurements, target_sentence
from rde.interface.mcp.resident_reasoning import sentence_slices


def previous(text, diagnostics=None):
    return {
        "author_source": text,
        "result": {
            "diagnostics": diagnostics
            or [
                {"issue": "INSUFFICIENT_OR_PADDED_PROSE", "repair": "generic"},
                {"issue": "PARAGRAPH_LENGTH_SCOPE", "repair": "span"},
            ]
        },
    }


def test_short_weather_report_gives_exact_whole_and_replacement_codepoints():
    raw = "雲層🌦️。" + "氣候日誌。"
    old = target_sentence(previous(raw))
    assert old["issue"] == "INSUFFICIENT_OR_PADDED_PROSE" and "length_feedback" not in old
    new = target_sentence(previous(raw), length_attempt=12)
    b = new["length_feedback"]
    assert new["issue"] == "PARAGRAPH_LENGTH_SCOPE" and new["sentence"] == 1
    assert b["retained_codepoints"] == len("雲層🌦️。") == 5
    assert b["codepoints"] == 10 and b["min_replacement"] == 115 and b["max_replacement"] == 120
    assert b["han"] == 6 and b["distinct_han"] == 6
    assert new["source_sha256"] == sha256(new["previous_text"].encode()).hexdigest()
    assert "115" in new["repair"] and "120" in new["repair"]


def test_can_shorten_a_different_slot_and_respects_replacement_cap_and_science():
    raw = "甲" * 150 + "。" + "乙" * 99 + "。" + "丙" * 9 + "。"
    new = target_sentence(previous(raw), length_attempt=7)
    b = new["length_feedback"]
    assert new["sentence"] != 2 and b["one_edit_length_feasible"]
    assert b["max_replacement"] == min(120, 230 - b["retained_codepoints"])
    for k in ("min_replacement", "max_replacement"):
        assert 120 <= b["retained_codepoints"] + b[k] <= 230
    exact = {
        "issue": "NUMERIC_CITATION_CONTEXT_MISMATCH",
        "sentence": 2,
        "repair": "核對原始讀數。",
    }
    science = target_sentence(
        previous(raw, [*previous(raw)["result"]["diagnostics"], exact]), length_attempt=11
    )
    assert (
        science["sentence"] == 2
        and science["issue"] == exact["issue"]
        and "核對原始讀數" in science["repair"]
    )


def test_unreachable_single_step_is_never_promised_at_the_budget_limit():
    raw = ("倉" * 148 + "。") * 3
    for attempt in (3, 12):
        t = target_sentence(previous(raw), length_attempt=attempt)
        b = t["length_feedback"]
        assert not b["one_edit_length_feasible"] and b["retained_codepoints"] > 230
        assert b["next_full_attempt"] == (4 if attempt == 3 else None)
        assert 0 <= b["min_step"] <= b["max_step"] <= 120
        assert (
            b["remaining_attempts_after_this"] == 12 - attempt and b["minimum_remaining_excess"] > 0
        )
        assert ("最後一次" if attempt == 12 else "第 4 稿") in t["repair"]


def test_native_han_gate_keeps_distinct_count_separate_from_raw_length_and_han_count():
    scope = {
        "group": "bin",
        "measure": "depth",
        "unit": "公分",
        "source_note": "庫存簿",
        "population": "儲位",
        "manuscript_protocol": "paragraph-v3",
    }
    raw = "貨" * 100 + "🌦️。" + "AA" * 22 + "。"
    old = check_paragraph(SimpleNamespace(id="fixture"), scope, {}, 2, raw, [])
    old_issue = next(
        d for d in old["result"]["diagnostics"] if d["issue"] == "INSUFFICIENT_OR_PADDED_PROSE"
    )
    assert "distinct_characters" not in old_issue and "minimum_distinct" not in old_issue
    record = check_paragraph(
        SimpleNamespace(id="fixture"), scope, {}, 2, raw, [], revision_length_feedback=True
    )
    d = next(
        d for d in record["result"]["diagnostics"] if d["issue"] == "INSUFFICIENT_OR_PADDED_PROSE"
    )
    assert d["measured_characters"] == 100 and d["distinct_characters"] == 1
    assert (
        d["minimum"] == 90
        and d["minimum_distinct"] == 35
        and "PARAGRAPH_LENGTH_SCOPE" not in record["result"]["issues"]
    )
    assert prose_measurements("甲{{字典}}甲🌡️Ｂ。")["distinct_han"] == 1
    assert len(sentence_slices(raw)) == 2
