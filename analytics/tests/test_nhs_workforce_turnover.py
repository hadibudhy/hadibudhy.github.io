"""Tests for the NHS England workforce turnover & benchmarking case study."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "public" / "data" / "nhs-workforce-turnover-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "nhs-workforce-turnover.json"


def test_nhs_metrics_and_hypotheses() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert len(metrics["nationalSeries"]) == 17
    latest = metrics["nationalSeries"][-1]
    assert latest["period"] == "202509 to 202609"
    assert latest["fteRatePct"] == 9.78
    assert latest["hcRatePct"] == 10.23

    cov = metrics["sources"]["benchmarkCoverage"]
    assert cov["matchedProviderTrusts"] == 201
    assert cov["matchedIcbs"] == 30
    assert cov["unmatchedOrgs"] == 22

    hyps = metrics["hypotheses"]
    assert hyps["H1"]["status"] == "supported"
    assert hyps["H1"]["infraShareOfNetIncreasePct"] > 50.0
    assert hyps["H2"]["status"] == "supported"
    assert hyps["H2"]["regionalRange25_26Pp"] < hyps["H2"]["regionalRange17YrMeanPp"] * 0.5
    assert hyps["H3"]["status"] == "rejected"
    assert hyps["H3"]["top20Overlap"] == 20
    assert hyps["H4"]["status"] == "inconclusive"


def test_nhs_manifest_and_duckdb_check() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "nhs-workforce-turnover"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 3
    for rel in manifest["artifacts"]:
        assert (ROOT / "public" / rel.lstrip("/")).is_file()

    if (ROOT / "analysis_data" / "portfolio-sources" / "nhs-turnover.zip").is_file():
        res = subprocess.run(
            [sys.executable, str(ROOT / "projects" / "nhs-workforce-turnover" / "check.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, res.stderr
