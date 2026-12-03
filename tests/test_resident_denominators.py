"""Counterfactual fixtures exercise real native operations on two non-medical datasets."""

import hashlib
import json

import pandas as pd
import pytest

from rde.interface.mcp.resident import PARAGRAPH_ACTIONS, observations
from rde.interface.mcp.resident_denominators import audit_denominator_roles, observations_as_facts


DATASETS = {
    "inventory": (
        "aisle",
        "mass",
        [("north", 12.5), ("north", 9), ("north", None), ("cold", 4), ("empty", None), (None, 3)],
    ),
    "weather": (
        "station",
        "rainfall",
        [
            ("ridge", None),
            ("ridge", 0),
            ("island", 1),
            ("island", 2),
            ("island", 3),
            ("island", 6),
            ("dry", None),
        ],
    ),
}
CHECKS = [
    ("全表完整列是本次分析的基礎，故此分母可直接用於所有計算。", "contradicted"),
    ("所有統計量均可共用同一個分母。", "contradicted"),
    ("計算平均數及中位數至少需要兩筆有效測量。", "contradicted"),
    ("計算平均數、中位數及樣本標準差至少需要兩筆有效觀測。", "contradicted"),
    ("計算樣本標準差至少需要一筆有效資料。", "contradicted"),
    ("樣本標準差的分母為 n。", "contradicted"),
    ("計算樣本標準差至少需要兩筆有效觀測。", "supported"),
    ("計算平均數及中位數至少需要一筆有效測量。", "supported"),
    ("樣本標準差以 n−1 為分母。", "supported"),
    ("因無法用同一分母覆蓋所有計算，請區分計算層級。", "indeterminate"),
    ("完整率只以本組納入的列數作為分母。", "indeterminate"),
    ("計算中位數時，團隊至少收兩筆才報告。", "indeterminate"),
    ("請說明分母。", "indeterminate"),
    ("四分位數以 (n-1)*p 定位。", "indeterminate"),
    ("樣本標準差的分母為 n+1 嗎？", "indeterminate"),
    ("濕度與重量的樣本標準差都利用 n 次重算，分母有待說明。", "indeterminate"),
]


def native_receipts(dataset):
    group, measure, rows = dataset
    frame = pd.DataFrame(rows, columns=[group, measure])
    packets, documents = {}, {}
    for action in PARAGRAPH_ACTIONS:
        observation = observations(frame, {"group": group, "measure": measure}, action)
        data = {"payload": {"observation": observation}}
        raw = json.dumps(data, ensure_ascii=False).encode()
        sha = hashlib.sha256(raw).hexdigest()
        artifact_id = hashlib.sha256(action.encode() + bytes.fromhex(sha)).hexdigest()
        packets[action] = {
            "observation": observation,
            "observation_receipt": {"artifact_id": artifact_id, "sha256": sha},
        }
        documents[artifact_id] = (sha, data)
    return packets, documents


@pytest.mark.parametrize("dataset", DATASETS.values(), ids=DATASETS.keys())
@pytest.mark.parametrize("sentence,expected", CHECKS)
def test_shadow_counterfactuals_and_verifiable_locators(dataset, sentence, expected):
    packets, docs = native_receipts(dataset)
    author = "🌦。" + sentence
    result = audit_denominator_roles(author, observations_as_facts(packets))
    (item,) = result["claims"]
    assert result["mode"] == "shadow" and result["total_sentences"] == 2
    assert item["verdict"] == expected and item["quote"] == author[item["start"] : item["end"]]
    assert bool(item["locators"]) == (expected != "indeterminate")
    for ref in item["locators"]:
        sha, value = docs[ref["artifact_id"]]
        assert sha == ref["sha256"]
        for key in ref["pointer"].split("/")[1:]:
            value = value[int(key)] if isinstance(value, list) else value[key]
        assert isinstance(value, (float, int)) or value is None
        assert "value" not in ref


def test_numerical_coincidence_and_missing_evidence_do_not_establish_a_universal_claim():
    # Input has two rows, one valid observation, no computable sample SD.
    dataset = ("shelf", "mass", [("同", 1), ("同", None)])
    packets, _ = native_receipts(dataset)
    author = "分母可用於所有計算。"
    assert (
        audit_denominator_roles(author, observations_as_facts(packets))["claims"][0]["verdict"]
        == "indeterminate"
    )
    assert (
        audit_denominator_roles("計算中位數至少需要兩筆。", [])["claims"][0]["code"]
        == "METHOD_NOT_OBSERVED"
    )
    packets["data_quality"]["observation_receipt"]["sha256"] = "unverified"
    with pytest.raises(ValueError, match="UNVERIFIED_DENOMINATOR_RECEIPT"):
        observations_as_facts(packets)
