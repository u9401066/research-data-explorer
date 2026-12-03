from hashlib import sha256

import pytest

from rde.interface.mcp.resident_protocol_v3 import evidence_selection_feedback, presentation_schema


def example():
    author = "𠀀保留第一句的欄位[R1.1]與數量。編修第二句的{{R3.3}}、[R4.4]。"
    hashed = sha256(author.encode()).hexdigest()
    selected = ["R1.1", "R2.2", "R6.6"]
    missing = [("{{R3.3}}", "R3.3"), ("[R4.4]", "R4.4")]
    start = author.index("數量")
    return {
        "attempt": 3,
        "author_source": author,
        "author_source_sha256": hashed,
        "presentation": {"evidence_ids": selected},
        "result": {
            "issues": ["INLINE_CARD_NOT_SELECTED"],
            "diagnostics": [
                {
                    "issue": "INLINE_CARD_NOT_SELECTED",
                    "reference": ref,
                    "start": author.index(token),
                    "end": author.index(token) + len(token),
                }
                for token, ref in missing
            ],
            "native_number_checks": [
                {
                    "verified": True,
                    "reference": "R2.2",
                    "quote": "數量",
                    "start": start,
                    "end": start + 2,
                    "author_source_sha256": hashed,
                }
            ],
        },
    }


def test_full_selection_reports_exact_deficit_and_the_original_unchanged_sentence():
    previous = example()
    menu = presentation_schema(["R1.1", "R2.2", "R3.3", "R4.4", "R6.6"], [], False)
    feedback = evidence_selection_feedback(previous, menu, 1)
    assert feedback["prior_author_source_sha256"] == previous["author_source_sha256"]
    assert (feedback["max_items"], feedback["remaining_slots"], feedback["excess_if_added"]) == (
        3,
        0,
        2,
    )
    assert feedback["selected"] == previous["presentation"]["evidence_ids"]
    assert feedback["selected_in_unchanged_sentences"] == ["R1.1", "R2.2"]
    for item in feedback["missing"]:
        text = previous["author_source"][item["start"] : item["end"]]
        assert item["reference"] in text and item["selectable"] is True
    assert len(feedback["missing"]) == 2
    assert evidence_selection_feedback(previous, menu)["selected_in_unchanged_sentences"] == []
    assert "超過名額" in feedback["guidance"]


def test_uses_the_actual_menu_and_ignores_old_or_unbound_diagnostics():
    prior = example()
    prior["presentation"]["evidence_ids"] = ["R1.1"]
    menu = presentation_schema(["R1.1", "R3.3"], [], False)
    feedback = evidence_selection_feedback(prior, menu, 1)
    assert [(r["reference"], r["selectable"]) for r in feedback["missing"]] == [
        ("R3.3", True),
        ("R4.4", False),
    ]
    assert feedback["remaining_slots"] == 1 and feedback["excess_if_added"] == 0
    assert "不在選單" in feedback["guidance"]
    prior["result"]["diagnostics"][0]["start"] += 1
    assert [r["reference"] for r in evidence_selection_feedback(prior, menu, 1)["missing"]] == [
        "R4.4"
    ]
    prior["presentation"]["evidence_ids"] = ["R1.1", "R2.2"]
    limited = evidence_selection_feedback(prior, menu, 1)
    assert limited["previously_selected_unavailable"] == ["R2.2"]
    assert limited["remaining_slots"] == 1
    assert evidence_selection_feedback(prior, menu, 1)["selected_in_unchanged_sentences"] == [
        "R1.1",
        "R2.2",
    ]
    prior["result"]["native_number_checks"][0]["author_source_sha256"] = "wrong"
    assert evidence_selection_feedback(prior, menu, 1)["selected_in_unchanged_sentences"] == [
        "R1.1"
    ]
    prior["result"]["issues"] = []
    assert evidence_selection_feedback(prior, menu, 1) is None
    assert evidence_selection_feedback(None, menu) is None


def test_rejects_replaced_author_or_wrong_edit_boundary():
    prior = example()
    menu = presentation_schema([], [], False)
    with pytest.raises(ValueError, match="Editable sentence"):
        evidence_selection_feedback(prior, menu, 8)
    prior["author_source"] += "。"
    with pytest.raises(ValueError, match="author bytes"):
        evidence_selection_feedback(prior, menu)
