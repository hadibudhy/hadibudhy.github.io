"""Check the publication from its committed aggregates. No raw files or ML packages needed."""
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "public/data"
EVIDENCE = json.loads((DATA / "evidence/fresh-retail.json").read_text(encoding="utf-8"))
RESULTS = json.loads((DATA / "fresh-retail-metrics.json").read_text(encoding="utf-8"))
FINAL = RESULTS["final"]
WEEKS = RESULTS["development"] + [FINAL]


def checksum(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_verified_analysis_and_source_contract():
    checks = EVIDENCE["validation"]
    assert checks["metricsSha256"] == checksum(ROOT / "public" / checks["metricsFile"].lstrip("/"))
    for name, expected in checks["analysisHashes"].items():
        assert checksum(ROOT / "projects/fresh-retail" / name) == expected, name
    audit = RESULTS["audit"]
    assert audit["hashes"] == EVIDENCE["source"]["sha256"]
    assert audit["train"]["rows"] == 4500000 and audit["eval"]["rows"] == 350000
    assert audit["train"]["distinctIds"] == audit["eval"]["distinctIds"]
    assert audit["train"]["distinctIds"]["product_id"] == 865
    assert audit["train"]["zeroDailySalesByState"] == [46944, 5771, 148045]
    for part in ("train", "eval"):
        profile = audit[part]
        assert len(profile["fields"]) == 19
        assert sum(profile["dayCounts"]) == profile["rows"]
        assert sum(profile["hours"]["flags"][6:22]) == profile["totalFlags"]
        assert profile["totalFlags"] == profile["partialHours"] + 16 * profile["dayCounts"][2]
        assert sum(profile["hours"]["flagsWithSales"][6:22]) == profile["flagHoursWithSales"]
    holdout = audit["eval"]
    assert holdout["dayCounts"] == [206562, 130897, 12541]
    assert holdout["flagHoursWithSales"] == 31277
    assert holdout["partialHours"] == FINAL["targetHours"] == 813375
    assert sum(holdout["hours"]["flags"][16:22]) - holdout["dayCounts"][2]*6 == 568018
    assert round(100*568018/FINAL["targetHours"], 1) == 69.8


def test_rolling_validation_and_selection():
    assert len(WEEKS) == 5 and FINAL["from"] == "2024-06-26"
    for i, week in enumerate(WEEKS):
        assert date.fromisoformat(week["from"]) == date(2024, 5, 29) + timedelta(weeks=i)
        assert date.fromisoformat(week["through"]) == date.fromisoformat(week["from"]) + timedelta(days=6)
        assert week["trainingWeeks"] == 4 + i
        for k, methods in week["capacities"].items():
            for row in methods.values():
                assert 0 <= row["hours"] <= methods["ceiling"]["hours"] <= week["targetHours"]
                assert 0 < row["stores"] <= 898
                assert row["pairsWithFlags"] <= int(k)
            assert methods["quota"]["stores"] == methods["localModel"]["stores"]
        main = week["capacities"]["5000"]
        assert main["partial7"]["hours"] > main["all7"]["hours"]
        assert main["model"]["hours"] - main["partial28"]["hours"] >= .01 * week["targetHours"]
        assert abs(main["partial28"]["hours"] - main["quota"]["hours"]) < .01 * week["targetHours"]
    means = {k: sum(w["capacities"]["5000"][k]["hours"]/w["targetHours"] for w in WEEKS[:-1])/4
             for k in ("partial7", "partial28", "all7", "zero7")}
    assert max(means, key=means.get) == RESULTS["rule"] == "partial28"
    assert round(means["partial28"]*100, 2) == 16.23


def test_final_review_arithmetic_and_guardrails():
    cells = FINAL["capacities"]["5000"]
    total = FINAL["targetHours"]
    assert [cells[k]["hours"] for k in ("zero7", "all7", "partial7", "partial28", "quota", "model")] == [
        86732, 114398, 120291, 122074, 121449, 130736]
    assert cells["quota"]["stores"] == 896
    assert cells["quota"]["stores"] - cells["partial28"]["stores"] == 41
    assert cells["partial28"]["hours"] - cells["quota"]["hours"] == 625
    assert round(100*cells["ceiling"]["hours"]/total, 2) == 25.22
    assert sum(FINAL["targetByDay"]) == total
    for k, c in cells.items():
        assert sum(FINAL["coveredByDay"][k]) == c["hours"]
        for groups in FINAL["segments"].values():
            assert sum(row["selected"][k] for row in groups.values()) == 5000
            assert sum(row["covered"][k] for row in groups.values()) == c["hours"]
            assert sum(row["target"] for row in groups.values()) == total
    for key, a, b in [("partial7_minus_all7","partial7","all7"), ("model_minus_rule","model","partial28"),
                      ("rule_minus_quota","partial28","quota"), ("localModel_minus_quota","localModel","quota")]:
        delta = FINAL["intervals"][key]
        assert delta["pp"] == pytest.approx(100*(cells[a]["hours"]-cells[b]["hours"])/total,abs=1e-6)
        for unit in ("store_id", "product_id"):
            low, high = delta[unit]
            assert low < delta["pp"] < high
            if key == "rule_minus_quota":
                assert high < 1
            elif unit == "product_id":
                assert low < 0
    lower = FINAL["segments"]["salesHistory"]["lower"]["covered"]
    assert lower["model"] - lower["partial28"] == 8180
    assert FINAL["robustness"]["sameMixHours"] == 130741
    weighted = FINAL["robustness"]["pastSalesWeightedShare"]
    assert round(weighted["model"]-weighted["partial28"],2) == .51
    all_flags = FINAL["alternateTargets"]["allFlags"]
    assert all_flags["total"] == FINAL["allHours"] == 1014031
    assert [round(all_flags["hours"][k]*100/FINAL["allHours"],1) for k in ["all7","model"]] == [18,13.9]


def test_sales_errors_are_pooled_not_averaged():
    for week in WEEKS:
        sales = week["sales"]
        for k in ("last", "mean4", "clear4"):
            absolute = sum(sales[part]["scores"][k]["absoluteError"] for part in ["clear","partial","full"])
            assert sales["all"]["scores"][k]["wape"] == pytest.approx(absolute/sales["all"]["volume"]*100,abs=1e-6)
        assert sales["all"]["scores"]["clear4"]["wape"] > sales["all"]["scores"]["mean4"]["wape"]
    assert FINAL["salesFallbackRows"] == 19783
    assert [round(FINAL["sales"]["all"]["scores"][k]["wape"],2) for k in ["last","mean4","clear4"]] == [42.88,40.31,41.91]
    assert [round(FINAL["sales"]["all"]["scores"][k]["bias"],2) for k in ["mean4","clear4"]] == [-8.98,-7.60]
    assert FINAL["intervals"]["clear4_minus_mean4_all"]["product_id"][0] > 0
    assert FINAL["intervals"]["clear4_minus_mean4_clear"]["product_id"][0] < 0
