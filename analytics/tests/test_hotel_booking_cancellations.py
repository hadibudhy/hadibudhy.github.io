"""Tests for the hotel booking cancellations & revenue exposure case study."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "public" / "data" / "hotel-cancellations-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "hotel-booking-cancellations.json"
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"


def test_hotel_cancellations_metrics_and_hypotheses() -> None:
    m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert m["source"]["rawRows"] == 119390
    assert m["source"]["validCommercialRows"] == 117398
    assert m["source"]["excludedRows"] == 1992

    # H1: Non Refund PMS artifact & Online TA dominance
    nr = m["nonRefundAudit"]
    assert nr["rawRows"] == 14587
    assert nr["rawCancelRatePct"] > 99.0
    assert nr["exactDuplicatePct"] > 90.0
    assert nr["prtCountryPct"] > 90.0
    assert nr["groupsAndOfflineTaPct"] > 90.0

    by_seg = {s["segment"]: s for s in m["segmentExposure"]}
    assert by_seg["Online TA"]["canceledRevSharePct"] > 60.0
    assert by_seg["Online TA"]["noDepositCanceledRevSharePct"] > 75.0
    assert by_seg["Online TA"]["noDepositLateCancelRevSharePct"] > 60.0
    assert by_seg["Online TA"]["exactDedupCanceledRevSharePct"] > 80.0
    ota = by_seg["Online TA"]
    assert ota["p25AdrEur"] <= ota["medianAdrEur"] <= ota["p75AdrEur"]
    assert ota["medianAdrEur"] < ota["meanAdrEur"]
    resort_peak = next(r for r in m["hotelSeasonality"] if r["hotel"] == "Resort Hotel" and r["season"] == "Peak (Jul-Aug)")
    assert resort_peak["p25AdrEur"] <= resort_peak["medianAdrEur"] <= resort_peak["p75AdrEur"]
    assert resort_peak["medianAdrEur"] < resort_peak["meanAdrEur"]

    # H3 & H4: Out-of-time backtest, leakage diagnostic, queue capture, and calibration drift
    bt = m["temporalBacktest"]
    models = bt["models"]
    auc_gain = models["bookingTimeHgb"]["rocAuc"] - models["policyBaseline"]["rocAuc"]
    assert auc_gain > 0.10
    assert bt["bootstrap"]["aucDiffHgbVsPolicy"]["ciLow"] > 0.05
    assert models["leakyHgbDiagnostic"]["rocAuc"] > models["bookingTimeHgb"]["rocAuc"]
    assert abs(models["bookingTimeHgb"]["calibrationGapPp"]) >= 2.0

    top20 = bt["queueCapture"]["top20"]
    assert top20["bookingTimeHgbExpectedLoss"]["canceledRevCapturePct"] > top20["policyBaselineExpectedLoss"]["canceledRevCapturePct"]
    assert top20["bookingTimeHgbExpectedLoss"]["canceledRevCapturePct"] > top20["bookedValueOnly"]["canceledRevCapturePct"]
    assert top20["bookingTimeHgbExpectedLoss"]["actualCancelRatePct"] > top20["policyBaselineExpectedLoss"]["actualCancelRatePct"]
    assert top20["bookingTimeHgbExpectedLoss"]["actualCancelRatePct"] > top20["bookedValueOnly"]["actualCancelRatePct"]

    # Sensitivities hold
    for key in ("bookedIn2017Only", "exactDedupTest"):
        sens = bt["sensitivities"][key]
        assert sens["hgbAuc"] - sens["policyAuc"] > 0.08
        assert sens["hgbTop20CapturePct"] > sens["policyTop20CapturePct"]


def test_hotel_cancellations_manifest_and_duckdb() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "hotel-booking-cancellations"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 3
    for rel in manifest["artifacts"]:
        assert (ROOT / "public" / rel.lstrip("/")).is_file()

    csv_path = ROOT / "analysis_data" / "portfolio-sources" / "hotels.csv"
    if csv_path.is_file():
        sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
        assert hashlib.sha256(csv_path.read_bytes()).hexdigest() == sources["hotels.csv"]["sha256"]
        res = subprocess.run(
            [sys.executable, str(ROOT / "projects" / "hotel-booking-cancellations" / "check.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr
