from rde.interface.mcp.resident_citations import numeric_links
from rde.interface.mcp.resident_protocol_v3 import citation_revisions
import pytest


SCOPE = {"group": "bin", "unit": "cm", "manuscript_protocol": "paragraph-v3"}


def card(statistic="mean_difference", **kwargs):
    return dict(
        label=statistic, statistic=statistic, value=3.247, unit="cm", pointer="/native/0", **kwargs
    )


def grade(clause, cards, selected, *, explain=True, number="3.25"):
    start = clause.index(number)
    item = {
        "issue": "UNBOUND_AUTHOR_NUMBER",
        "start": start,
        "end": start + len(number),
        "quote": number,
        "numeric": number,
    }
    return numeric_links(clause, SCOPE, cards, [item], selected_ids=selected, explain=explain)


@pytest.mark.parametrize(
    ("text", "reason", "facts"),
    [
        ("🌥平均數差為 3.25 cm。", "groups", {"expected_groups": ["A", "B"], "detected_groups": []}),
        (
            "B組減A組平均數差為 3.25 cm。",
            "contrast_direction",
            {"detected": "reference_minus_comparison"},
        ),
        ("A組及B組平均數差為 3.25 cm。", "contrast_direction", {"detected": "ambiguous"}),
        ("A組減B組中位數差為 3.25 cm。", "statistic", {"statistic": "mean_difference"}),
        (
            "A組減B組平均數差及標準差為 3.25 cm。",
            "multiple_statistics",
            {"detected": ["mean_difference", "sd"]},
        ),
        ("A組減B組平均數差為 3.25 km。", "unit", {"expected_unit": "cm"}),
        ("A組減B組平均數差為 3.25 cm²。", "extended_unit", {"expected_unit": "cm"}),
    ],
)
def test_actionable_failure_preserves_original_verdict_and_offsets(text, reason, facts):
    cards = {"1.1": card(group="A", reference_group="B")}
    old, old_links = grade(text, cards, ["R1.1"], explain=False)
    new, links = grade(text, cards, ["R1.1"])
    assert old_links == links == [] and len(new) == len(old) == 1
    assert "citation_checks" not in old[0] and new[0]["repair"] != old[0]["repair"]
    assert {k: v for k, v in old[0].items() if k != "repair"} == {
        k: v for k, v in new[0].items() if k not in {"repair", "citation_checks"}
    }
    (check,) = new[0]["citation_checks"]
    assert check["reference"] == "R1.1" and check["condition"] == reason
    assert all(check[k] == v for k, v in facts.items())
    if reason in {"groups", "contrast_direction"}:
        assert (check["comparison_group"], check["reference_group"]) == ("A", "B")
    assert text[new[0]["start"] : new[0]["end"]] == "3.25"


def test_same_value_ambiguity_missing_selection_and_precision_are_distinct():
    text = "A組減B組平均數差為 3.25 cm。"
    same = card(group="A", reference_group="B")
    cards = {"1.1": same, "1.2": {**same, "pointer": "/native/1"}}
    ok = grade(text, cards, ["R1.2"])
    assert ok == grade(text, cards, ["R1.2"], explain=False)
    assert not ok[0] and ok[1][0]["pointer"] == "/native/1"
    both = grade(text, cards, ["R1.1", "R1.2"])[0][0]
    assert {d["reference"] for d in both["citation_checks"]} == {"R1.1", "R1.2"}
    assert {d["condition"] for d in both["citation_checks"]} == {"ambiguous_cards"}
    wrong = text.replace("3.25", "-3.25")
    assert (
        grade(wrong, cards, ["R1.1"], number="-3.25")[0][0]["citation_checks"][0]["condition"]
        == "value"
    )
    inline = text.replace("cm", "cm{{R1.2}}")
    assert (
        grade(inline, cards, ["R1.1"])[0][0]["citation_checks"][0]["condition"]
        == "unselected_inline"
    )
    assert grade(text, cards, [])[0][0]["citation_checks"][0]["condition"] == "no_selected_card"
    assert (
        grade(text, cards, ["R9.1"])[0][0]["citation_checks"][0]["condition"]
        == "unknown_or_nonnumeric_card"
    )
    assert (
        grade("平均值為 3.25 cm。", {"1.1": card("mean")}, ["R1.1"])[0][0]["citation_checks"][0][
            "condition"
        ]
        == "dataset_scope"
    )


def test_next_edit_is_bounded_to_its_sentence_and_retains_value_matched_candidates():
    other = {"reference": "R2.1", "condition": "statistic"}
    many = [{"reference": f"R1.{n}", "condition": "value"} for n in range(1, 8)] + [other]
    base = {"numeric": "6", "repair": "核對卡片", "citation_checks": many}
    rows = [{**base, "start": i, "end": i + 1, "sentence": i // 4} for i in range(8)]
    preview = citation_revisions([*rows[:1], *rows], 1)
    assert [h["start"] for h in preview] == [4, 5, 6]
    assert all(
        h["citation_checks"][0] == other and h["other_candidate_count"] == 5 for h in preview
    )
    assert [h["start"] for h in citation_revisions([*rows[:1], *rows])] == [0, 1, 2]
    assert citation_revisions([{"issue": "old"}]) == []
