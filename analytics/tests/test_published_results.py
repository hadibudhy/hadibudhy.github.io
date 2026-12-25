"""Check arithmetic in the public snapshots without redownloading mutable sources."""
from collections import Counter
import hashlib
import json
import math
from statistics import NormalDist
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "public/data"


def load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def evidence(name):
    return load("evidence/" + name)


def test_retail_months_and_fixed_cohort():
    record = evidence("customer-retention")["metrics"]
    source = ROOT / "public" / record["monthlyFile"].lstrip("/")
    assert hashlib.sha256(source.read_text().encode()).hexdigest() == record["monthlySha256LF"]
    rows = json.loads(source.read_text())
    assert [r["month"] for r in rows] == ["2010-12"] + [f"2011-{m:02d}" for m in range(1, 12)]
    assert sum(r["orders"] for r in rows) == 17754
    assert sum(r["sales"] for r in rows) == pytest.approx(8393215.11, abs=0.01)
    assert all(0 < r["customers"] <= r["orders"] for r in rows)
    first, second = record["first_six_months"], record["next_six_months"]
    assert math.ceil(first["customers"]/10) == first["leaders"] == 272
    assert round(100 * (first["sales_share"] - second["fixed_group_sales_share"]), 1) == 11.4


def test_ad_assignment_effect_and_interval():
    m = evidence("experiment-metrics")["metrics"]
    v = m["visit_itt"]
    n, k = v["treatment_users"], v["control_users"]
    assert n + k == m["rows"]
    for treated, control, expected in [
        (m["treatment_conversions"], m["control_conversions"], [0.115, 0.108, 0.122]),
        (v["treatment_visits"], v["control_visits"], [1.034, 1.006, 1.063]),
    ]:
        a, b = treated/n, control/k
        half = 1.96 * math.sqrt(a*(1-a)/n + b*(1-b)/k)
        assert [round(100 * (a-b+d), 3) for d in (0, -half, half)] == expected
    assert round(100 * m["exposed_conversions"]/m["exposed_users"], 2) == 5.38


def test_session_definitions():
    check = evidence("product-event-foundation")["validation"]
    assert sum(check["eventCounts"].values()) == check["eventRows"] == 885129
    f = check["sessionFunnel"]
    counts = [f[name] for name in ("any_purchase_sessions", "view_cart_purchase_sessions", "same_product_sequence_sessions")]
    assert [round(100*n/f["user_session_pairs"], 2) for n in counts] == [4.96, 4.22, 4.21]
    assert counts[0]-counts[1] == 3649 and counts[1]-counts[2] == 41


def test_fraud_review_cost():
    test = evidence("fake-job-detection")["validation"]["untouched_test"]
    for model, reviews in [("combined_model", 130), ("text_only_model", 214), ("combined_default_threshold", 124)]:
        row = test[model]
        tp = row["true_positives"]
        assert tp + row["false_positives"] == reviews
        assert round(tp/test["fraudulent_rows"], 4) == row["recall"]
        assert round(2*tp/(reviews+test["fraudulent_rows"]), 4) == row["f1"]


def test_complaint_fixture():
    record = evidence("complaintflow-ai-triage")
    fixture = ROOT / record["source"]["path"]
    assert hashlib.sha256(fixture.read_text().encode()).hexdigest() == record["source"]["sha256"]
    rows = json.loads(fixture.read_text())
    m = record["metrics"]
    assert len(rows) == m["cases"] == m["routedCases"] + m["escalatedCases"]
    assert Counter(row["slice"] for row in rows) == {k: v["cases"] for k, v in m["sliceResults"].items()}
    assert m["routedCases"]/len(rows) == m["citationCoverageAllCases"]


def test_financial_margin():
    fact = evidence("financial-metrics")["workedExample"]
    assert round(100*fact["netIncomeUsd"]/fact["revenueUsd"], 2) == fact["netMarginPercent"]
    assert fact["revenueUsd"]*len(fact["filings"]) == 735366000000


def test_complaints_matched_windows():
    rows = load("cfpb-complaint-monitoring-metrics")["monthly"]
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(payload).hexdigest() == evidence("cfpb-complaint-monitoring")["source"]["apiSnapshotSha256"]
    assert sum(r["complaints"] for r in rows) == 3440308
    for r in rows:
        for facet in ("issues", "company_responses", "timely_responses"):
            assert sum(r[facet].values()) == r["complaints"]
    prior, later = rows[:9], rows[12:]
    assert [r["month"][5:] for r in prior] == [r["month"][5:] for r in later]
    before, after = (sum(r["complaints"] for r in group) for group in (prior, later))
    assert after - before == 669000 and round(100*(after/before-1), 1) == 58.0
    issue = "Incorrect information on your report"
    delta = sum(b["issues"][issue]-a["issues"][issue] for a, b in zip(prior, later))
    assert delta == 405137 and round(100*delta/(after-before), 1) == 60.6
    pre = sorted(r["complaints"] for r in rows if r["month"] < "2026-03")
    post = sorted(r["complaints"] for r in rows if r["month"] >= "2026-03")
    assert len(pre) == 14 and len(post) == 7
    assert pre[0] == 98710 and pre[-1] == 163786
    assert post[0] == 203512 and post[-1] == 222879
    assert (pre[6] + pre[7]) / 2 == 143972.5 and post[3] == 213483


def test_search_ranking():
    data = load("amazon-search-ranking-metrics")
    baseline, candidate = data["test_results"].values()
    for metric, delta in data["paired_query_bootstrap_delta"].items():
        assert candidate[metric] - baseline[metric] == pytest.approx(delta["mean_delta"])
        low, high = delta["confidence_interval_95"]
        assert 0 < low < delta["mean_delta"] < high
    old, new = data["test_top10_label_counts"].values()
    assert [new[k]["count"] - old[k]["count"] for k in ("E", "I")] == [264, 14]
    assert all(sum(v["count"] for v in group.values()) == 89468 for group in (old, new))
    grid = data["model_selection"]["grid"]
    assert len(grid) == 24
    best = data["model_selection"]["tuning_ndcg"]
    assert round(min(g["tuning_ndcg"] for g in grid), 4) == 0.7812
    assert round(best, 4) == 0.7937
    assert all(g["tuning_ndcg"] < best for g in grid if g["weights"][1] > 0 or g["weights"][2] > 0)


def test_recommendation_scores():
    data = load("otto-session-recommendations-metrics")["validation"]
    for name, model in data["models"].items():
        score = 0
        for action, weight in {"clicks": .1, "carts": .3, "orders": .6}.items():
            for key in ("hits", "denominator"):
                assert sum(group[name][key][action] for group in data["prefix_length_groups"].values()) == model[key][action]
            score += weight * model["hits"][action]/model["denominator"][action]
        assert score == pytest.approx(model["weighted_recall_at_20"])
    base, recent = data["models"].values()
    order_gain = .6 * (recent["by_type"]["orders"] - base["by_type"]["orders"])
    assert round(100 * order_gain / (recent["weighted_recall_at_20"] - base["weighted_recall_at_20"])) == 74


def test_coverage_and_weighting():
    m = evidence("college-program-outcome-coverage")["validation"]["matchedFields"]
    assert m["publicHigher"] == 264 and m["fields"] == 338
    assert [round(100*m[key], 1) for key in ("publicCoverage", "nonprofitCoverage")] == [36.7, 17.0]
    assert round(100*(15415+9257+611)/(28446+37394+1372), 1) == 37.6


def test_hazard_denominators():
    sectors = evidence("business-network-hazard-screen")["findings"]["sector_summary"]
    for row in sectors:
        share = 100 * row["establishments_high_or_very_high"]/row["establishments"]
        assert share == pytest.approx(row["high_or_very_high_establishment_share_pct"])
    retail = next(r for r in sectors if r["sector"] == "Retail trade")
    assert round(retail["hurricane_high_among_rated_establishment_pct"] *
                 retail["hurricane_rated_establishment_coverage_pct"]/100, 1) == 20.9


def test_ride_hail_week():
    metrics = evidence("marketplace-experience")["metrics"]
    assert sum(metrics["weekday_trip_counts"].values()) == metrics["recorded_rows"] == 4965012
    before, after = metrics["monthly_report_annual_means"]["trips_per_day"]
    assert round(100*(after/before-1), 1) == 2.0


def test_mta_windows():
    metrics = evidence("mta-congestion-audit")["metrics"]
    assert metrics["facilities"] * metrics["weeks"] == metrics["facility_week_observations"]
    full, recent = metrics["pretrend_slope_test"], metrics["recent_pretrend"]
    assert full["slope_log_points_per_year"] > 0 > recent["slope_log_points_per_year"]
    for window in (full, recent):
        low, high = window["ci95_log_points_per_year"]
        assert low < 0 < high and window["p_value"] > .05

def test_account_ranking_and_frequency_ties():
    record = evidence("customer-retention")["metrics"]
    file = ROOT / "public" / record["comparisonFile"].lstrip("/")
    assert hashlib.sha256(file.read_text().encode()).hexdigest() == record["comparisonSha256LF"]
    data = json.loads(file.read_text())
    assert data["laterBuyers"] - data["returningBuyers"] == 1579
    assert round(100 * (1 - data["returningSales"] / data["laterSales"]), 1) == 22.9
    assert [row["percent"] for row in data["comparisons"]] == [5, 10, 20]
    for row in data["comparisons"]:
        assert row["size"] == math.ceil(data["eligibleBuyers"] * row["percent"] / 100)
        scores, boundary = row["scores"], row["frequencyBoundary"]
        assert 0 < boundary["slots"] <= boundary["tied"]
        assert scores["spend"]["sales"] > boundary["sales"][1] >= scores["orders"]["sales"] >= boundary["sales"][0]
        assert scores["spend"]["returned"] < boundary["returned"][0] <= scores["orders"]["returned"] <= boundary["returned"][1]
        assert all(0 <= value["returned"] <= row["size"] for value in scores.values())
        assert scores["recency"]["sales"] < scores["orders"]["sales"]
    primary = data["comparisons"][1]
    spend, orders = primary["scores"]["spend"], primary["scores"]["orders"]
    assert primary["overlapSpendOrders"] == 182
    assert spend["returned"] == 256 and orders["returned"] == 264
    assert round(spend["sales"] - orders["sales"]) == 190828
    assert round(100 * spend["sales"] / data["returningSales"], 1) == 59.2
    assert round(100 * primary["frequencyBoundary"]["sales"][1] / data["laterSales"], 1) == 42.3


def test_november_order_value_bridge():
    october, november = load("retail-monthly")[-2:]
    sales = november["sales"] / october["sales"]
    orders = november["orders"] / october["orders"]
    assert [round(100 * (ratio-1), 1) for ratio in (sales, orders, sales/orders)] == [11.8, 37.7, -18.8]


def test_campaign_sample_size_sensitivity():
    metrics = evidence("experiment-metrics")["metrics"]
    plan = metrics["planningScenario"]
    n = metrics["visit_itt"]
    p0 = metrics["control_conversions"] / n["control_users"]
    diff = metrics["treatment_conversions"] / n["treatment_users"] - p0
    critical = NormalDist().inv_cdf(1 - plan["alphaTwoSided"] / 2)
    power = NormalDist().inv_cdf(plan["power"])
    for effect, key in [(diff, "fullLiftUsersPerArm"), (diff/2, "halfLiftUsersPerArm")]:
        p1, pooled = p0 + effect, p0 + effect / 2
        se_null = math.sqrt(2 * pooled * (1 - pooled))
        se_alt = math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))
        assert math.ceil(((critical * se_null + power * se_alt) / effect) ** 2) == plan[key]
    assert [plan["fullLiftUsersPerArm"], plan["halfLiftUsersPerArm"]] == [29663, 105089]
