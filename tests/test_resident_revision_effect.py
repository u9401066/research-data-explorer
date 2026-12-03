from types import SimpleNamespace

from rde.interface.mcp.research_plans import write_once
from rde.interface.mcp.resident_paragraphs import (
    check_paragraph,
    paragraph_path,
    repetition_diagnostic,
    revision_effect,
)
from rde.interface.mcp.resident_protocol_v3 import target_sentence


def test_repeated_inventory_clause_targets_second_occurrence_and_preserves_neighbors():
    # A semicolon is a clause delimiter for repetition but not a sentence edit boundary.
    original = "本次倉庫盤點採用同一份貨架清單記錄每一個儲位的存量"
    middle = "作業備註；" + original + "。"
    last = "廠房的溫度計已在作業開始前完成校正。"
    raw = original + "。" + middle + last
    scope = {
        "source_note": "倉庫交接表",
        "population": "儲位",
        "unit": "箱",
        "measure": "count",
        "group": "bay",
    }
    rec = check_paragraph(SimpleNamespace(id="inventory"), scope, {}, 2, raw, [])
    diagnostic = next(
        d for d in rec["result"]["diagnostics"] if d["issue"] == "WITHIN_PARAGRAPH_REPETITION"
    )
    first = diagnostic["first_occurrence"]
    assert diagnostic["sentence"] == 1
    assert (
        raw[first["start"] : first["end"]]
        == raw[diagnostic["start"] : diagnostic["end"]]
        == original
    )
    target = target_sentence({"author_source": raw, "result": {"diagnostics": [diagnostic]}})
    assert target["sentence"] == 1 and target["previous_text"] == middle
    assert repetition_diagnostic(original + "。" + last, []) is None
    assert repetition_diagnostic("同組。" * 3, []) is None
    assert repetition_diagnostic(original + "。", [{"author_source": raw}]) == {
        "issue": "REPEATED_PARAGRAPH_CONTENT"
    }


def test_same_prose_can_select_new_evidence_and_returning_to_an_older_failed_candidate_is_traceable(
    tmp_path,
):
    def item(text, cards, status):
        return {
            "author_source": text,
            "presentation": {"evidence_ids": cards},
            "result": {"status": status},
        }

    a = item("原始存量。", ["warehouse"], "repair")
    b = item("修訂後的存量。", ["warehouse"], "repair")
    write_once(paragraph_path(tmp_path, 9, 1), a)
    write_once(paragraph_path(tmp_path, 9, 2), b)
    first_try = revision_effect(tmp_path, 9, 2, a, a["author_source"], a["presentation"])
    assert first_try == {
        "base_attempt": 1,
        "prose_changed": False,
        "presentation_changed": False,
        "matching_failed_attempt": 1,
    }
    other_evidence = revision_effect(
        tmp_path, 9, 2, a, a["author_source"], {"evidence_ids": ["climate"]}
    )
    assert other_evidence["presentation_changed"] and not other_evidence["prose_changed"]
    assert other_evidence["matching_failed_attempt"] is None
    returned = revision_effect(tmp_path, 9, 3, b, a["author_source"], a["presentation"])
    assert returned["prose_changed"] and returned["matching_failed_attempt"] == 1
    # A previously accepted abstract or an identically worded different paragraph is not a failed retry.
    write_once(paragraph_path(tmp_path, 10, 1), item(a["author_source"], ["warehouse"], "observed"))
    assert (
        revision_effect(tmp_path, 10, 3, b, a["author_source"], a["presentation"])[
            "matching_failed_attempt"
        ]
        is None
    )
