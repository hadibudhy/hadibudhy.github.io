"""Tests for the bank telemarketing targeting case study."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "public" / "data" / "bank-telemarketing-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "bank-telemarketing-targeting.json"
INVENTORY_JSON = ROOT / "analysis_data" / "inventory.json"


def test_bank_telemarketing_metrics_and_hypotheses() -> None:
    m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    src = m["source"]
    assert src["rawRows"] == 41188
    assert src["subscriptions"] == 4640
    assert src["exactDuplicateRows"] == 12
    assert src["pdaysSentinel999Rows"] == 39673
    assert src["activeMonths"] == 26

    # H1: Random CV overstates pre-call macro HGB by >= 0.10 AUC
    rand_macro = m["randomCvIllusion"]["preCallMacroHgb"]["rocAuc"]
    wf = m["walkForwardBacktest"]
    wf_macro = wf["models"]["preDialPlusMacroHgb"]["pooledRocAuc"]
    assert rand_macro - wf_macro >= 0.10

    # H2: Repeat-contact drop narrows below 1.0 pp in 2008, stays > 10 pp in 2009 and 2010
    for yr, op in [("2008", "lt1"), ("2009", "gt10"), ("2010", "gt10")]:
        rows = {r["campBand"]: r["conversionRatePct"] for r in m["campaignSimpson"]["byYear"][yr]}
        drop = rows["1"] - rows["6+"]
        if op == "lt1":
            assert drop < 1.0
        else:
            assert drop > 10.0

    # H3: Simple 3-field rule beats pre-dial HGB and macro HGB in within-month AUC and Top-20% capture
    rule_m = wf["models"]["simpleRule"]
    hgb_m = wf["models"]["preDialHgb"]
    macro_m = wf["models"]["preDialPlusMacroHgb"]
    assert rule_m["withinMonthRocAuc"] > hgb_m["withinMonthRocAuc"]
    assert rule_m["withinMonthRocAuc"] > macro_m["withinMonthRocAuc"]
    assert wf["bootstrap"]["simpleRuleVsMacroHgb"]["withinMonthAucDiff"]["ciLow"] > 0.0
    assert wf["bootstrap"]["simpleRuleVsPreDialHgb"]["withinMonthAucDiff"]["ciLow"] > 0.0

    top20 = wf["monthlyQueueCapture"]["top20"]
    assert top20["simpleRule"]["capturePct"] > top20["preDialHgb"]["capturePct"]
    assert top20["simpleRule"]["capturePct"] > top20["preDialPlusMacroHgb"]["capturePct"]

    # H4: Out-of-time calibration drift >= 5.0 pp across pre-dial models
    assert abs(rule_m["calibrationGapPp"]) >= 5.0
    assert abs(hgb_m["calibrationGapPp"]) >= 5.0
    assert abs(macro_m["calibrationGapPp"]) >= 5.0


def test_bank_telemarketing_manifest_and_duckdb() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "bank-telemarketing-targeting"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 3
    for rel in manifest["artifacts"]:
        assert (ROOT / "public" / rel.lstrip("/")).is_file()

    zip_path = ROOT / "analysis_data" / "raw" / "bank_marketing.zip"
    if zip_path.is_file() and INVENTORY_JSON.is_file():
        inv = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
        expected_sha = next(item["sha256"] for item in inv if item["name"] == "bank_marketing")
        assert hashlib.sha256(zip_path.read_bytes()).hexdigest() == expected_sha
        res = subprocess.run(
            [sys.executable, str(ROOT / "projects" / "bank-telemarketing-targeting" / "check.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr
