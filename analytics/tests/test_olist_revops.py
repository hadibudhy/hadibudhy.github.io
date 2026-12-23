"""Reconcile Olist's published aggregate funnel and the channel adjustment."""
from pathlib import Path
import hashlib
import json

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "public/data"
REPORT = json.loads((DATA/"olist-revops-metrics.json").read_text())
CHANNELS = REPORT["channels"]


def digest(file):
    return hashlib.sha256(file.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def test_olist_release():
    checks = json.loads((DATA/"evidence/olist-revops.json").read_text())["validation"]
    assert checks["metricsSha256"] == digest(DATA/"olist-revops-metrics.json")
    for name,expected in checks["analysisHashes"].items():
        assert digest(ROOT/"projects/olist-revops"/name) == expected
    audit = REPORT["audit"]
    assert audit["wins"]-audit["linkedSellers"] == 462 and audit["lateWins"] == 17
    assert audit["negativeLag"] == audit["excludedWithinPeriod"] == 1


def test_olist_funnel():
    total,focus = REPORT["overall"],REPORT["focus"]
    assert total["leads"]-total["wins"] == 5454
    assert total["wins"]-total["d30"]["active"] == 448
    assert total["d60"]["active"]-total["d30"]["active"] == 83
    assert sum(c["leads"] for c in CHANNELS.values()) == focus["leads"] == 3968
    assert sum(c["wins"] for c in CHANNELS.values()) == focus["wins"] == 333
    for key in ["d14","d30","d60","any30"]:
        for metric in ["active","cents"]:
            assert sum(c[key][metric] for c in CHANNELS.values()) == focus[key][metric]
    for r in [total,focus,*CHANNELS.values()]:
        assert r["d14"]["active"] <= r["d30"]["active"] <= r["d60"]["active"] <= r["wins"] <= r["leads"]
        assert r["d30"]["active"] <= r["any30"]["active"]
    search = [CHANNELS[k] for k in ("paid_search","organic_search")]
    assert sum(r["wins"]-r["d30"]["active"] for r in search) == 241


def test_olist_cohort_adjustment():
    weights=REPORT["weights"]
    assert len(weights)==5 and sum(weights)==pytest.approx(1)
    for i,w in enumerate(weights):
        assert w == pytest.approx(sum(c["months"][i]["leads"] for c in CHANNELS.values())/3968)
    for c in CHANNELS.values():
        for key in ("d14","d30","d60"):
            rates=[m[key]["active"]/m["leads"] for m in c["months"]]
            assert sum(a*b for a,b in zip(weights,rates)) == pytest.approx(c["adjusted"][key])
    a,b=CHANNELS["organic_search"],CHANNELS["paid_search"]
    assert a["d30"]["active"]/a["leads"] < b["d30"]["active"]/b["leads"]
    assert a["adjusted"]["d30"] > b["adjusted"]["d30"]
    assert round(b["adjusted"]["value"]-a["adjusted"]["value"],2)==5.33
    for metric in ["activationPP","valueBRL"]:
        low,high=REPORT["intervals"]["organic_search-paid_search"][metric]
        assert low < 0 < high
    for x,y in [(a,b),(a["early"],b["early"]),(a["late"],b["late"])]:
        assert y["d30"]["cents"]/y["leads"] > x["d30"]["cents"]/x["leads"]
    assert [round((r["d30"]["cents"]-r["d30"]["maxCents"])/100/r["leads"],2) for r in (a,b)] == [3.71,7.85]
