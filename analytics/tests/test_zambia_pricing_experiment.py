"""Tests for the LSHTM Zambia randomized pricing experiment case study."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "public" / "data" / "zambia-pricing-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "zambia-pricing-experiment.json"
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"


def test_zambia_metrics_and_uncertainty() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    arms = {a["discount"]: a for a in metrics["phase2Arms"]}
    assert [arms[k]["households"] for k in ("20% off", "40% off", "60% off", "80% off")] == [40, 39, 41, 40]
    assert [arms[k]["purchased"] for k in ("20% off", "40% off", "60% off", "80% off")] == [12, 18, 32, 39]
    assert [arms[k]["effectivePriceZmw"] for k in ("20% off", "40% off", "60% off", "80% off")] == [150, 100, 50, 0]
    assert arms["20% off"]["uptakePct"] == 30.0
    assert arms["40% off"]["uptakePct"] == 46.2
    assert arms["60% off"]["uptakePct"] == 78.0
    assert arms["80% off"]["uptakePct"] == 97.5
    for a in arms.values():
        assert a["ciLowPct"] < a["uptakePct"] < a["ciHighPct"]

    comp_80_20 = next(c for c in metrics["pairwiseComparisons"] if c["fromArm"] == "20% off" and c["toArm"] == "80% off")
    assert comp_80_20["diffPp"] == 67.5
    assert 0.0 < comp_80_20["ciLowPp"] < comp_80_20["diffPp"] < comp_80_20["ciHighPp"]

    audit = metrics["statedWtpAudit"]
    assert audit["missingCount"] == 11
    assert audit["missingAmongBuyers"] == 11
    assert audit["missingAmongNonBuyers"] == 0
    assert audit["nonBuyersStatedEqEffectivePrice"] == 23
    assert audit["nonBuyersStatedGtEffectivePrice"] == 4
    assert audit["buyersStatedLtEffectivePrice"] == 0

    comm = metrics["communitySubgroups"]
    assert len(comm["arms"]) == 8
    assert sum(r["households"] for r in comm["arms"]) == 160
    assert comm["interactionPValue"] > 0.05

    p1 = metrics["phase1Context"]["arms"]
    assert sum(r["households"] for r in p1) == 60
    assert [r["purchased"] for r in p1] == [2, 15, 23]


def test_zambia_sources_manifest_and_duckdb() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "zambia-pricing-experiment"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 3
    for rel in manifest["artifacts"]:
        assert (ROOT / "public" / rel.lstrip("/")).is_file()

    p1_csv = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase1.csv"
    p2_csv = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase2.csv"
    if p1_csv.is_file() and p2_csv.is_file():
        sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
        assert hashlib.sha256(p1_csv.read_bytes()).hexdigest() == sources["zambia-phase1.csv"]["sha256"]
        assert hashlib.sha256(p2_csv.read_bytes()).hexdigest() == sources["zambia-phase2.csv"]["sha256"]
        res = subprocess.run(
            [sys.executable, str(ROOT / "projects" / "zambia-pricing-experiment" / "check.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr
