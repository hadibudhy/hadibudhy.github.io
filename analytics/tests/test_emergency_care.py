"""Check the public aggregate release without downloading raw data in CI."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "public/data"
REPORT = json.loads((DATA / "emergency-care-metrics.json").read_text())
EVIDENCE = json.loads((DATA / "evidence/emergency-care.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def test_source_and_publication():
    assert REPORT["sourceSha256"] == EVIDENCE["source"]["sha256"]
    assert sha(DATA/"emergency-care-metrics.json") == EVIDENCE["validation"]["metricsSha256"]
    for name, expected in EVIDENCE["validation"]["analysisHashes"].items():
        assert sha(ROOT/"projects/emergency-care"/name) == expected
    assert REPORT["analysisRows"] == 158*REPORT["sites"] == 4740


def test_duration_partitions_and_drivers():
    a,b = [row["totals"] for row in REPORT["years"]]
    assert b[0]-a[0] == 36432
    for n,short,four,eight,twelve in (a,b):
        assert n == short+four and four >= eight >= twelve >= 0
    changes = [b[i]-a[i] for i in (2,3,4)]
    assert changes == [52226,32134,16589]
    assert [changes[0]-changes[1],changes[1]-changes[2],changes[2]] == [20092,15545,16589]
    for name,delta,share in zip(REPORT["fields"][2:],changes,[73.0,83.9,86.4]):
        d = REPORT["drivers"][name]
        assert d["rate"]+d["volume"] == pytest.approx(delta)
        assert d["change"] == delta
        assert round(100*d["rate"]/delta,1) == share
        assert d["sitesRateUp"]+d["sitesRateDown"] == REPORT["sites"]


def test_paired_period_errors():
    first, last = REPORT["years"]
    for year in (first,last):
        f = year["forecast"]
        periods = f["periods"]
        assert len(periods)==13
        assert sum(p["observed"] for p in periods)==year["totals"][2]
        for method in ("recent","annualRate","oracleVolume","seasonal"):
            rate = sum(p[method] for p in periods) * 100 / year["totals"][2]
            assert rate == pytest.approx(f[method]["wape"], abs=.00001)
        assert f["oracleVolume"]["wape"] < f["recent"]["wape"]
    assert first["forecast"]["recent"]["wape"] > first["forecast"]["annualRate"]["wape"]
    assert last["forecast"]["recent"]["wape"] < last["forecast"]["annualRate"]["wape"]
    lower, upper = last["forecast"]["paired"]["interval"]
    assert lower < 0 < upper
    assert last["forecast"]["paired"]["sitesBetter"] == 17
    assert last["forecast"]["paired"]["periodsBetter"] == 8
