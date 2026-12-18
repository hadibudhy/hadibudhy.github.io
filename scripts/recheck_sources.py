"""Reproduce the additional sensitivity checks from local snapshots. Run at the repo root."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import runpy
import sys
from pathlib import Path

import duckdb
import pandas as pd

from generate_chart_replacements import annual_microsoft_metrics, load_retail_data
from generate_commercial_energy_and_college_outcomes import load_scorecard, shared_field_coverage
from generate_two_new_business_analyses import CBP_ZIP, FEMA_FILE, analyze_network_risk, verify_snapshot

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analytics"))
from load_rees46 import load_source

DATA = ROOT / "public/data"
RAW = ROOT / "analysis_data/raw"
GROWTH = ROOT / "analysis_data/growth_sources"


def evidence(case):
    return json.loads((DATA / f"evidence/{case}.json").read_text(encoding="utf-8"))


def check_hash(path, expected):
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != expected:
            raise ValueError(f"Source changed at {path}")


def compare_accounts(sales):
    """Freeze ranks in December–May. Evaluate all lists on the same June–November data."""
    prior = sales[sales.InvoiceDate < "2011-06-01"].groupby("CustomerID").agg(
        spend=("revenue", "sum"), orders=("InvoiceNo", "nunique"), recency=("InvoiceDate", "max")
    )
    follow = sales[(sales.InvoiceDate >= "2011-06-01") & (sales.InvoiceDate < "2011-12-01")]
    later = follow.groupby("CustomerID").revenue.sum()
    outcomes = later.reindex(prior.index, fill_value=0)
    total = float(later.sum())
    comparisons = []
    for percent in [5, 10, 20]:
        size = math.ceil(len(prior) * percent / 100)
        # ID is a stable tie-breaker. Future behavior never determines list membership.
        lists = {key: prior.sort_values([key, "CustomerID"], ascending=[False, True]).index[:size]
                 for key in prior.columns}
        scores = {}
        for key, ids in lists.items():
            selected = outcomes.loc[ids]
            scores[key] = {"returned": int(selected.gt(0).sum()), "sales": round(float(selected.sum()), 3)}
        # Extreme tie assignments bound the possible scores. They are not deployable rules.
        cutoff = int(prior.orders.loc[lists["orders"][-1]])
        fixed = outcomes[prior.orders > cutoff]
        tied = outcomes[prior.orders == cutoff]
        slots = size - len(fixed)
        extremes = [tied.nsmallest(slots), tied.nlargest(slots)]
        comparisons.append({
            "percent": percent, "size": size, "scores": scores,
            "overlapSpendOrders": len(lists["spend"].intersection(lists["orders"])),
            "frequencyBoundary": {
                "orders": cutoff, "tied": len(tied), "slots": slots,
                "returned": [int(fixed.gt(0).sum() + group.gt(0).sum()) for group in extremes],
                "sales": [round(float(fixed.sum() + group.sum()), 3) for group in extremes],
            },
        })
    return {
        "rankingPeriod": "2010-12 through 2011-05",
        "evaluationPeriod": "2011-06 through 2011-11",
        "eligibleBuyers": len(prior), "laterBuyers": len(later), "laterSales": round(total, 3),
        "returningBuyers": int(outcomes.gt(0).sum()), "returningSales": round(float(outcomes.sum()), 3),
        "comparisons": comparisons,
    }


def retail(write=False):
    _, _, sales, _, _ = load_retail_data()
    months = sales[sales.InvoiceDate < "2011-12-01"].groupby(sales.InvoiceDate.dt.strftime("%Y-%m"))
    monthly = months.agg(sales=("revenue", "sum"), orders=("InvoiceNo", "nunique"),
                         customers=("CustomerID", "nunique")).reset_index(names="month")
    monthly["sales"] = monthly.sales.round(2)
    assert len(monthly) == 12
    path = DATA / "retail-monthly.json"
    rows = monthly.to_dict(orient="records")
    if write:
        path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    assert json.loads(path.read_text()) == rows
    comparison = compare_accounts(sales)
    result = DATA / "retail-account-comparison.json"
    if write:
        result.write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
    assert json.loads(result.read_text()) == comparison
    assert len(sales) == 397884 and comparison["eligibleBuyers"] == 2718
    assert comparison["laterBuyers"] == 3471
    leaders = comparison["comparisons"][1]["scores"]["spend"]
    assert leaders["returned"] == 256
    assert round(100 * leaders["sales"]/comparison["laterSales"], 1) == 45.6
    prior = sales[sales.InvoiceDate < "2011-06-01"].groupby("CustomerID").revenue.sum()
    assert round(100 * prior.nlargest(272).sum()/prior.sum(), 1) == 57.1
    print("Retail account comparison", comparison["comparisons"][1])


def events():
    source = RAW / "rees46-electronics-events.csv.gz"
    check_hash(source, evidence("product-event-foundation")["source"]["sha256"])
    with duckdb.connect() as db:
        assert load_source(db, source) == 885129
        # Compare paths in a session with paths that also require a common product ID.
        db.execute("""
            create temp table ordered as
            select *, row_number() over (
                partition by user_id, user_session order by event_time, source_row_number
            ) as n
            from raw.events where user_session is not null
        """)
        assert db.sql("""select count(distinct (user_id,user_session))
                         from ordered where event_type='purchase'""").fetchone()[0] == 24348
        for keys, expected in [("user_id,user_session", 20699), ("user_id,user_session,product_id", 20658)]:
            count = db.sql(f"""
                with views as (
                  select {keys}, min(n) v from ordered where event_type='view' group by all
                ), carts as (
                  select {keys}, min(n) c from ordered join views using ({keys})
                  where event_type='cart' and n > v group by all
                )
                select count(distinct (user_id,user_session)) from ordered join carts using ({keys})
                where event_type='purchase' and n > c
            """).fetchone()[0]
            assert count == expected
            print("Ordered paths", keys, count)


def coverage():
    data, _ = load_scorecard()
    stats = shared_field_coverage(data)
    assert stats == evidence("college-program-outcome-coverage")["validation"]["matchedFields"]
    print("Equal-weight coverage across shared fields", stats)
    verify_snapshot(CBP_ZIP)
    verify_snapshot(FEMA_FILE)
    _, _, findings = analyze_network_risk()
    assert findings == evidence("business-network-hazard-screen")["findings"]
    for row in findings["sector_summary"]:
        print(row["sector"], "high hurricane share of all establishments",
              row["hurricane_rated_establishment_coverage_pct"] * row["hurricane_high_among_rated_establishment_pct"] / 100)


def mobility():
    hashes = evidence("marketplace-experience")["source"]["sha256"]
    for name, bucket, size in [("hourly", "hour", 24), ("weekday", "weekday", 7)]:
        source = GROWTH / f"hvf_{name}_2019.json"
        check_hash(source, hashes[f"february_2019_{name}_aggregation"])
        rows = json.loads(source.read_text())
        assert [int(row[bucket]) for row in rows] == list(range(size))
        assert sum(int(row["trips"]) for row in rows) == 4965012
    source = GROWTH / "data_reports_monthly.csv"
    check_hash(source, hashes["monthly_reports_2024_2025"])
    df = pd.read_csv(source)
    frame = df[df["License Class"].eq("FHV - High Volume")].set_index("Month/Year").sort_index().loc["2024-01":"2025-12"]
    assert len(frame) == frame.index.nunique() == 24
    for key in ["Trips Per Day", "Unique Drivers", "Avg Hours Per Day Per Driver"]:
        values = frame[key].astype(str).str.replace(",", "", regex=False).astype(float)
        changes = 100 * (values.iloc[12:].to_numpy() / values.iloc[:12].to_numpy() - 1)
        print(key, values.iloc[:12].mean(), values.iloc[12:].mean(), changes[:6].mean(), changes[6:].mean())
    source = GROWTH / "mta_bridge_daily_car_counts.json"
    check_hash(source, evidence("mta-congestion-audit")["source"]["sha256"])
    mta = runpy.run_path(str(next((ROOT / "projects/growth-analytics").glob("03*/src/analyze_mta_comparator.py"))))
    df = pd.read_json(source)
    assert len(df) == 27080 and not df.duplicated(["date", "facility_id"]).any()
    df["week"] = df.date.dt.to_period("W-SAT").dt.start_time
    df["treated"] = df.facility_id.isin(mta["TREATED_FACILITIES"]).astype(int)
    panel = df.groupby(["week", "facility_id", "treated"], as_index=False).traffic_count.sum()
    panel["log_traffic"] = panel.traffic_count.map(math.log1p)
    policy = pd.Timestamp("2025-01-05")
    report, sample = mta["describe"](panel, policy)
    assert report["n_week_facility"] == 3880
    assert round(report["pretrend_test"]["slope_log_points_per_year"], 4) == 0.0155
    print("Full pre-period", report["pretrend_test"])
    recent = mta["pretrend_slope"](sample[sample.event_week >= -104], policy)
    assert round(recent["slope_log_points_per_year"], 4) == -0.0045
    assert [round(v, 4) for v in recent["ci95_log_points_per_year"]] == [-0.0303, 0.0213]
    print("Last 104 pre-weeks", recent)


def finance():
    metrics = annual_microsoft_metrics()
    facts = json.loads((RAW / "sec_microsoft_companyfacts.json").read_text())["facts"]["us-gaap"]
    example = evidence("financial-metrics")["workedExample"]
    for metric in ("revenue", "netIncome"):
        matches = [r for r in facts[example[metric + "Tag"]]["units"]["USD"]
                   if r["form"] == "10-K" and r.get("start") == "2023-07-01" and r["end"] == "2024-06-30"]
        assert len({r["accn"] for r in matches}) == len(matches) == 3
        assert {r["val"] for r in matches} == {example[metric + "Usd"]}
    print("SEC annual measures", metrics)


if __name__ == "__main__":
    checks = [retail, events, coverage, mobility, finance]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", help="Select retail, events, coverage, mobility or finance.")
    parser.add_argument("--write-retail", action="store_true", help="Rebuild the monthly and account comparison data.")
    args = parser.parse_args()
    by_name = {check.__name__: check for check in checks}
    for name in args.cases or by_name:
        if name not in by_name:
            parser.error(f"Unknown check {name}")
        if name == "retail":
            retail(args.write_retail)
        else:
            by_name[name]()
