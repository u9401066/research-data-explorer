"""Check attribution of one native scalar without inventing author text."""

import pytest

from rde.interface.mcp.resident_paragraphs import claim_context
from rde.interface.mcp.resident_protocol_v3 import citation_revisions, target_sentence

CARDS = {
    "1.1": {
        "label": "distribution/groups/X/median",
        "statistic": "median",
        "group": "X",
        "pointer": "/groups/0/median",
        "artifact_id": "a",
        "sha256": "1" * 64,
    },
    "2.1": {
        "label": "group_contrasts/comparisons/Y/median_difference",
        "statistic": "median_difference",
        "group": "Y",
        "reference_group": "X",
        "pointer": "/comparisons/0/median_difference",
    },
}


def grade(text):
    return claim_context(text, CARDS, strict_contrasts=True, statistic_labels=True)


@pytest.mark.parametrize(
    ("label", "ref", "wanted", "actual"),
    [
        ("中位數差異", "1.1", "median_difference", "median"),
        ("平均值之差距", "1.1", "mean_difference", "median"),
        ("difference in medians", "1.1", "median_difference", "median"),
        ("median difference", "1.1", "median_difference", "median"),
        ("mean", "2.1", "mean", "median_difference"),
        ("下四分位數", "1.1", "q1", "median"),
        ("缺測百分比", "1.1", "missing_percent", "median"),
    ],
)
@pytest.mark.parametrize("pattern", ["LABEL（{{RREF}}）", "LABEL : ({{RREF}})", "LABEL為{{RREF}}"])
def test_typed_scalar_reports_native_pointer_and_exact_original_offsets(
    label, ref, wanted, actual, pattern
):
    source = (
        "🌏另一個研究問題。該指標 " + pattern.replace("LABEL", label).replace("REF", ref) + "。"
    )
    (issue,) = grade(source)
    (check,) = issue["citation_checks"]
    assert issue["issue"] == "CITATION_METRIC_MISMATCH"
    assert (check["claimed_statistic"], check["statistic"]) == (wanted, actual)
    assert source[slice(*check["label_span"])] == label
    assert source[slice(*check["token_span"])] == "{{R" + ref + "}}"
    assert source[issue["start"] : issue["end"]] == issue["quote"]
    assert check["pointer"] == CARDS[ref]["pointer"]
    issue["sentence"] = 1
    entry = {"author_source": source, "result": {"diagnostics": [issue]}}
    target = target_sentence(entry)
    assert target["sentence"] == 1
    assert target["citation_feedback"] == citation_revisions([issue])
    assert not citation_revisions([issue], 0)


@pytest.mark.parametrize(
    "text",
    [
        "中位數（{{R1.1}}）。",
        "中位數差異（{{R2.1}}）。",
        "Y組減X組中位數差值：{{R2.1}}。",
        "比較兩個中位數差異（{{R1.1}}、{{R2.1}}）。",
        "平均值差異為{{R1.1}}－{{R2.1}}。",
        "此欄並非中位數差異（{{R1.1}}）。",
        "若要估計中位數差異（{{R1.1}}），尚需其他資料。",
        "It is not a mean difference ({{R1.1}}).",
        "A standard error of the mean ({{R1.1}}).",
        "平均數差異另見原始紀錄（{{R1.1}}）。",
        "平均數和中位數（{{R1.1}}）用於判讀分布。",
    ],
)
def test_supported_selections_operands_and_qualified_language_are_left_to_review(text):
    assert not grade(text)


def test_group_direction_remains_checked_and_legacy_receipt_is_stable():
    assert {i["issue"] for i in grade("X組減Y組中位數差為{{R2.1}}。")} == {
        "CITATION_CONTRAST_DIRECTION"
    }
    assert not claim_context("中位數差異（{{R1.1}}）。", CARDS, strict_contrasts=True)
    assert grade("中位數差異（{{R1.1}}）。")
