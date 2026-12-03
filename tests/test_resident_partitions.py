from hashlib import sha256

import pytest

from rde.interface.mcp.resident_paragraphs import scope_numbers
from rde.interface.mcp.resident_partitions import declarations, verify_partitions


PROOF = {"artifact_id": "a" * 64, "sha256": "b" * 64, "pointer": "/payload/observation/groups"}
SCOPE = {
    "group": "zone",
    "measure": "mass",
    "unit": "kg",
    "source_note": "",
    "manuscript_protocol": "paragraph-v3",
}


@pytest.mark.parametrize(
    ("text", "levels", "status"),
    [
        ("😀依「zone」欄位分為 07、42、81 三組。平均值為42 kg。", ["81", "07", "42"], "verified"),
        ("zone field defines three categories: -3.5, +2, and 7.", ["7", "-3.5", "+2"], "verified"),
        ("按 zone 分為 07 與 42 共２組。", ["07", "42"], "verified"),
        ("按 zone 分為 7 與 42 兩組。", ["07", "42"], "mismatch"),
        ("按 zone 分為 07 與 42 三組。", ["07", "42"], "mismatch"),
        ("按 zone 分為 07 與 07 兩組。", ["07", "42"], "mismatch"),
        ("按 zone 分為 07 與 42 兩組。", ["07", "42", "81"], "mismatch"),
    ],
)
def test_exact_codes_count_and_source_spans(text, levels, status):
    (row,) = verify_partitions(
        text, declarations(text, "zone"), [{"group": x} for x in levels], PROOF
    )
    assert row["status"] == status
    assert row["author_source_sha256"] == sha256(text.encode()).hexdigest()
    for part in (row, *row["labels"], row["count"]):
        assert text[part["start"] : part["end"]] == part["quote"]
    spans = [*row["labels"], row["count"]] if status == "verified" else []
    remaining = scope_numbers(text, SCOPE, {}, dictionary_spans=spans)
    if "kg" in text:
        assert [item["quote"] for item in remaining] == ["42"]
    if status == "mismatch":
        assert remaining


@pytest.mark.parametrize(
    "text",
    [
        "按其他欄位分為07與42兩組。",
        "若依「zone」欄位分為07與42兩組。",
        "未依「zone」分為07與42兩組。",
        "平均值按zone分為07與42兩組。",
        "07與42兩組缺測率皆為0%。",
        "zone field defines two groups: 07, 42 kg.",
        "zone field defines two groups: 07, 42, 81 kg.",
        "ZONE field defines two groups: 07, 42.",
        "zone2 field defines two groups: 07, 42.",
        "範圍為07至42 kg。",
    ],
)
def test_measurements_other_fields_and_hypotheses_get_no_partition_credit(text):
    assert declarations(text, "zone") == []
