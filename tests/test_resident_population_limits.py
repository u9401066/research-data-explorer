from hashlib import sha256

import pytest

from rde.interface.mcp.resident_limits import population_limitations
from rde.interface.mcp.resident_paragraphs import scientific_issues

SCOPE = {
    "manuscript_protocol": "paragraph-v3",
    "source_note": "",
    "population": "觀測樣本",
    "measure": "mass",
}
ISSUE = "ACTION_UNSUPPORTED_REPRESENTATIVENESS"


@pytest.mark.parametrize(
    "text",
    [
        "這份摘要未評估樣本代表性。",
        "測量結果不反映母體代表性。",
        "本調查不評估觀察誤差或抽樣代表性。",
        "不構成對隨機抽樣代表性或統計顯著性的判斷。",
        "😀此處不评估随机抽样代表性、選樣偏差或統計顯著性。",
    ],
)
def test_genuine_limitation_is_located_and_leaves_other_checks_intact(text):
    (proof,) = population_limitations(text)
    for prefix in ("", "predicate_", "target_"):
        assert text[proof[prefix + "start"] : proof[prefix + "end"]] == proof[prefix + "quote"]
    assert (
        proof["polarity"] == "disclaimed"
        and proof["text_sha256"] == sha256(text.encode()).hexdigest()
    )
    assert not scientific_issues(text, SCOPE, limitations=[proof])


@pytest.mark.parametrize(
    "text",
    [
        "資料證實母體代表性。",
        "未評估樣本數但資料證實抽樣代表性。",
        "不評估年齡且能推估抽樣代表性。",
        "未評估抽樣代表性且確定其充分。",
        "不反映抽樣代表性，但結果確認樣本具有代表性。",
        "未評估抽樣代表性而資料確認樣本代表母群。",
        "並非未評估抽樣代表性。",
        "不得不評估抽樣代表性。",
    ],
)
def test_an_affirmative_or_competing_proposition_still_requires_a_sampling_basis(text):
    diagnostics = scientific_issues(text, SCOPE, limitations=population_limitations(text))
    assert ISSUE in [item["issue"] for item in diagnostics]
    assert all(text[d["start"] : d["end"]] == d["quote"] for d in diagnostics)


def test_a_disclaimer_cannot_license_a_new_design_or_statistical_result():
    text = "未評估隨機抽樣代表性。研究採隨機抽樣，結果統計上顯著。"
    checks = population_limitations(text)
    diagnostics = scientific_issues(text, SCOPE, limitations=checks)
    assert [(item["issue"], item["quote"]) for item in diagnostics] == [
        ("UNDOCUMENTED_STUDY_DESIGN", "隨機抽樣"),
        ("INFERENCE_OUTSIDE_DESCRIPTIVE_SCOPE", "統計上顯著"),
    ]
    assert diagnostics[0]["start"] == text.rindex("隨機抽樣")
    assert ISSUE in [d["issue"] for d in scientific_issues(text, SCOPE)]
