"""LSHTM Zambia randomized pricing experiment analysis.

Reads pinned local CSVs without modification, verifies SHA-256 digests,
analyzes Phase 2 (primary, n=160) and Phase 1 (context, n=60), separates
stated willingness to pay from randomized purchase behavior, and writes
public/data/zambia-pricing-metrics.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"
PHASE1_CSV = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase1.csv"
PHASE2_CSV = ROOT / "analysis_data" / "portfolio-sources" / "zambia-phase2.csv"
METRICS_OUT = ROOT / "public" / "data" / "zambia-pricing-metrics.json"

Z_95 = 1.959963984540054


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson_ci(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / denom
    return max(0.0, center - half), min(1.0, center + half)


def newcombe_wilson_diff(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    """Difference p2 - p1 with Newcombe-Wilson 95% CI (Method 10)."""
    p1 = k1 / n1
    p2 = k2 / n2
    l1, u1 = wilson_ci(k1, n1)
    l2, u2 = wilson_ci(k2, n2)
    diff = p2 - p1
    lo = diff - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2)
    hi = diff + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2)
    return diff, lo, hi


def cochran_armitage_trend(counts: list[tuple[int, int, float]]) -> tuple[float, float]:
    """Two-sided Cochran-Armitage trend test for (successes, n, score)."""
    n_tot = sum(n for _, n, _ in counts)
    k_tot = sum(k for k, _, _ in counts)
    p_bar = k_tot / n_tot
    x_bar = sum(n * x for _, n, x in counts) / n_tot
    num = sum(k * (x - x_bar) for k, _, x in counts)
    var = p_bar * (1.0 - p_bar) * sum(n * (x - x_bar) ** 2 for _, n, x in counts)
    z = num / math.sqrt(var)
    p_val = 2.0 * float(stats.norm.sf(abs(z)))
    return z, p_val


def two_prop_sample_size(p1: float, p2: float, alpha: float = 0.05, power: float = 0.80) -> int:
    z_a = float(stats.norm.ppf(1.0 - alpha / 2.0))
    z_b = float(stats.norm.ppf(power))
    p_bar = (p1 + p2) / 2.0
    num = (z_a * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_b * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
    return math.ceil(num / ((p2 - p1) ** 2))


def main() -> None:
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    p1_sha = sha256_file(PHASE1_CSV)
    p2_sha = sha256_file(PHASE2_CSV)
    assert p1_sha == sources["zambia-phase1.csv"]["sha256"], "zambia-phase1.csv hash mismatch"
    assert p2_sha == sources["zambia-phase2.csv"]["sha256"], "zambia-phase2.csv hash mismatch"

    with PHASE1_CSV.open(encoding="utf-8-sig") as f:
        p1_rows = list(csv.DictReader(f))
    with PHASE2_CSV.open(encoding="utf-8-sig") as f:
        p2_rows = list(csv.DictReader(f))

    # 1. Verify Phase 2 household uniqueness, outcome coding, gift math, and arm counts
    assert len(p2_rows) == 160
    assert len({r["hhid"] for r in p2_rows}) == 160
    assert {r["outcome"] for r in p2_rows} == {"Yes", "No"}

    arm_order = ["20% off", "40% off", "60% off", "80% off"]
    expected_n = {"20% off": 40, "40% off": 39, "60% off": 41, "80% off": 40}
    for r in p2_rows:
        d_pct = int(r["discount"].split("%")[0])
        eff = int(r["effective_price"])
        assert eff == 250 * (100 - d_pct) // 100 - 50, (r["hhid"], d_pct, eff)

    # 2. Primary arm uptake & uncertainty
    arm_results = []
    trend_inputs = []
    arm_map: dict[str, tuple[int, int]] = {}
    for arm in arm_order:
        sub = [r for r in p2_rows if r["discount"] == arm]
        n = len(sub)
        assert n == expected_n[arm]
        k = sum(1 for r in sub if r["outcome"] == "Yes")
        d_pct = int(arm.split("%")[0])
        eff = int(sub[0]["effective_price"])
        lo, hi = wilson_ci(k, n)
        arm_map[arm] = (k, n)
        trend_inputs.append((k, n, float(d_pct)))
        arm_results.append({
            "discount": arm,
            "discountPct": d_pct,
            "listDiscountedPriceZmw": 250 * (100 - d_pct) // 100,
            "giftZmw": 50,
            "effectivePriceZmw": eff,
            "purchased": k,
            "households": n,
            "uptakePct": round(k / n * 100.0, 1),
            "ciLowPct": round(lo * 100.0, 1),
            "ciHighPct": round(hi * 100.0, 1),
        })

    z_trend, p_trend = cochran_armitage_trend(trend_inputs)

    # Pairwise Newcombe-Wilson comparisons & Fisher exact p-values
    comparisons = []
    for a, b in [("20% off", "40% off"), ("40% off", "60% off"), ("60% off", "80% off"), ("20% off", "80% off")]:
        k1, n1 = arm_map[a]
        k2, n2 = arm_map[b]
        diff, lo, hi = newcombe_wilson_diff(k1, n1, k2, n2)
        _, p_fisher = stats.fisher_exact([[k2, n2 - k2], [k1, n1 - k1]])
        comparisons.append({
            "fromArm": a,
            "toArm": b,
            "diffPp": round(diff * 100.0, 1),
            "ciLowPp": round(lo * 100.0, 1),
            "ciHighPp": round(hi * 100.0, 1),
            "fisherExactP": round(float(p_fisher), 6),
        })

    # Baseline balance & wealth-adjusted logistic regression check
    df2 = pd.DataFrame(p2_rows)
    df2["y"] = (df2["outcome"] == "Yes").astype(int)
    df2["discount_pct"] = df2["discount"].str.replace("% off", "", regex=False).astype(int)
    df2["wealth_f"] = df2["wealth"].astype(float)
    df2["discount_cat"] = pd.Categorical(df2["discount"], categories=arm_order, ordered=False)
    logit_adj = smf.logit("y ~ C(discount_cat) + C(community) + wealth_f", data=df2).fit(disp=False)
    # Marginal predicted uptake at observed covariate distribution for each arm
    adj_predictions = {}
    for arm in arm_order:
        tmp = df2.copy()
        tmp["discount_cat"] = pd.Categorical([arm] * len(tmp), categories=arm_order, ordered=False)
        adj_predictions[arm] = round(float(logit_adj.predict(tmp).mean() * 100.0), 1)

    # 3. Stated willingness to pay (separate from observed purchases)
    missing_wtp = [r for r in p2_rows if r["stated_wtp"].strip() == ""]
    miss_yes = sum(1 for r in missing_wtp if r["outcome"] == "Yes")
    miss_no = sum(1 for r in missing_wtp if r["outcome"] == "No")
    tot_yes = sum(1 for r in p2_rows if r["outcome"] == "Yes")
    tot_no = sum(1 for r in p2_rows if r["outcome"] == "No")
    _, miss_fisher_p = stats.fisher_exact([[miss_yes, tot_yes - miss_yes], [miss_no, tot_no - miss_no]])

    non_buyers_eq_eff = sum(
        1 for r in p2_rows if r["outcome"] == "No" and r["stated_wtp"].isdigit() and int(r["stated_wtp"]) == int(r["effective_price"])
    )
    non_buyers_gt_eff = sum(
        1 for r in p2_rows if r["outcome"] == "No" and r["stated_wtp"].isdigit() and int(r["stated_wtp"]) > int(r["effective_price"])
    )
    buyers_lt_eff = sum(
        1 for r in p2_rows if r["outcome"] == "Yes" and r["stated_wtp"].isdigit() and int(r["stated_wtp"]) < int(r["effective_price"])
    )
    above_list_250 = sum(1 for r in p2_rows if r["stated_wtp"].isdigit() and int(r["stated_wtp"]) > 250)

    # Compare observed uptake vs stated-WTP curves under 4 handling rules at P in [150, 100, 50, 0]
    wtp_sensitivity = []
    for arm in arm_order:
        eff = int([r["effective_price"] for r in p2_rows if r["discount"] == arm][0])
        k_obs, n_obs = arm_map[arm]
        obs_pct = k_obs / n_obs * 100.0
        complete = [r for r in p2_rows if r["stated_wtp"].isdigit()]
        naive_complete = sum(1 for r in complete if int(r["stated_wtp"]) >= eff) / len(complete) * 100.0
        # Sensitivity bounds over all 160 households:
        # Lower: missing buyers counted only if own effective_price >= eff;
        # boundary non-buyers (stated == effective_price) treated as stated_wtp - 1 (< eff_own).
        lower_bound = sum(
            1 for r in p2_rows
            if (
                r["stated_wtp"].isdigit()
                and (int(r["stated_wtp"]) - (1 if r["outcome"] == "No" and int(r["stated_wtp"]) == int(r["effective_price"]) else 0)) >= eff
            )
            or (not r["stated_wtp"].isdigit() and int(r["effective_price"]) >= eff)
        ) / len(p2_rows) * 100.0
        upper_bound = sum(
            1 for r in p2_rows
            if (r["stated_wtp"].isdigit() and int(r["stated_wtp"]) >= eff)
            or (not r["stated_wtp"].isdigit())
        ) / len(p2_rows) * 100.0
        wtp_sensitivity.append({
            "effectivePriceZmw": eff,
            "discount": arm,
            "observedUptakePct": round(obs_pct, 1),
            "naiveStatedCompletePct": round(naive_complete, 1),
            "naiveGapPp": round(naive_complete - obs_pct, 1),
            "sensitivityLowerPct": round(lower_bound, 1),
            "sensitivityUpperPct": round(upper_bound, 1),
        })

    # 4. Community subgroup analysis (exploratory + formal interaction check)
    community_arms = []
    for comm in ["George", "Matero"]:
        for arm in arm_order:
            sub = [r for r in p2_rows if r["community"] == comm and r["discount"] == arm]
            n = len(sub)
            k = sum(1 for r in sub if r["outcome"] == "Yes")
            lo, hi = wilson_ci(k, n)
            community_arms.append({
                "community": comm,
                "discount": arm,
                "effectivePriceZmw": int(sub[0]["effective_price"]),
                "purchased": k,
                "households": n,
                "uptakePct": round(k / n * 100.0, 1),
                "ciLowPct": round(lo * 100.0, 1),
                "ciHighPct": round(hi * 100.0, 1),
            })

    logit_int = smf.logit("y ~ discount_pct * C(community)", data=df2).fit(disp=False)
    int_term = "discount_pct:C(community)[T.Matero]"
    int_p = float(logit_int.pvalues[int_term])
    int_coef = float(logit_int.params[int_term])

    # 5. Phase 1 contextual analysis (n=60, separate design)
    assert len(p1_rows) == 60
    assert len({r["hhid"] for r in p1_rows}) == 60
    p1_order = ["25% off", "50% off", "75% off"]
    p1_arms = []
    p1_trend_in = []
    for arm in p1_order:
        sub = [r for r in p1_rows if r["discount"] == arm]
        n = len(sub)
        k = sum(1 for r in sub if r["outcome"] == "Yes")
        d_pct = int(arm.split("%")[0])
        lo, hi = wilson_ci(k, n)
        p1_trend_in.append((k, n, float(d_pct)))
        p1_arms.append({
            "discount": arm,
            "discountPct": d_pct,
            "purchased": k,
            "households": n,
            "uptakePct": round(k / n * 100.0, 1),
            "ciLowPct": round(lo * 100.0, 1),
            "ciHighPct": round(hi * 100.0, 1),
        })
    p1_z, p1_p = cochran_armitage_trend(p1_trend_in)
    p1_products = {}
    for prod in ["Kalingalinga", "Happy Tap", "SATO Tap", "Did not purchase"]:
        p1_products[prod] = sum(1 for r in p1_rows if r["hwf_purchased"] == prod)

    # 6. Operational trial sample-size sizing
    n_per_arm_45_55 = two_prop_sample_size(0.45, 0.55)
    n_per_arm_30_40 = two_prop_sample_size(0.30, 0.40)

    missing_summary = {
        col: sum(1 for r in p2_rows if r[col].strip() == "")
        for col in p2_rows[0]
        if any(r[col].strip() == "" for r in p2_rows)
    }

    payload = {
        "sources": {
            "phase1Sha256": p1_sha,
            "phase2Sha256": p2_sha,
            "phase1Households": len(p1_rows),
            "phase2Households": len(p2_rows),
            "phase2MissingColumns": missing_summary,
        },
        "phase2Arms": arm_results,
        "phase2Trend": {
            "cochranArmitageZ": round(z_trend, 3),
            "pValue": round(p_trend, 12),
        },
        "pairwiseComparisons": comparisons,
        "wealthAdjustedUptakePct": adj_predictions,
        "statedWtpAudit": {
            "completeCount": len(p2_rows) - len(missing_wtp),
            "missingCount": len(missing_wtp),
            "missingAmongBuyers": miss_yes,
            "missingAmongNonBuyers": miss_no,
            "missingBiasFisherP": round(float(miss_fisher_p), 5),
            "nonBuyersStatedEqEffectivePrice": non_buyers_eq_eff,
            "nonBuyersStatedGtEffectivePrice": non_buyers_gt_eff,
            "buyersStatedLtEffectivePrice": buyers_lt_eff,
            "statedAbove250ListPrice": above_list_250,
            "curveComparison": wtp_sensitivity,
        },
        "communitySubgroups": {
            "arms": community_arms,
            "interactionCoefLogOddsPerPct": round(int_coef, 4),
            "interactionPValue": round(int_p, 4),
        },
        "phase1Context": {
            "arms": p1_arms,
            "cochranArmitageZ": round(p1_z, 3),
            "pValue": round(p1_p, 6),
            "productsPurchased": p1_products,
        },
        "nextTrialSizing": {
            "alpha": 0.05,
            "power": 0.80,
            "minimumUsefulEffectPp": 10.0,
            "perArmAt45Vs55": n_per_arm_45_55,
            "perArmAt30Vs40": n_per_arm_30_40,
            "fourArmTotalAt45Vs55": n_per_arm_45_55 * 4,
        },
        "hypotheses": {
            "H1": {"status": "supported", "trendP": round(p_trend, 12), "diff80Vs20Pp": comparisons[3]["diffPp"]},
            "H2": {"status": "supported", "missingBiasFisherP": round(float(miss_fisher_p), 5), "inconsistentNonBuyers": non_buyers_eq_eff + non_buyers_gt_eff},
            "H3": {"status": "inconclusive", "interactionPValue": round(int_p, 4)},
            "H4": {"status": "supported", "phase1TrendP": round(p1_p, 6)},
        },
    }

    METRICS_OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("Wrote", METRICS_OUT)
    for a in arm_results:
        print(f"  {a['discount']} (eff {a['effectivePriceZmw']} ZMW): {a['purchased']}/{a['households']} = {a['uptakePct']}% [{a['ciLowPct']}%, {a['ciHighPct']}%] | adj={adj_predictions[a['discount']]}%")
    print(f"Trend z={z_trend:.3f}, p={p_trend:.3e}")
    print(f"80% vs 20% diff={comparisons[3]['diffPp']} pp [{comparisons[3]['ciLowPp']}, {comparisons[3]['ciHighPp']}], Fisher p={comparisons[3]['fisherExactP']}")
    print(f"Stated WTP missing: {miss_yes}/{tot_yes} buyers vs {miss_no}/{tot_no} non-buyers (Fisher p={miss_fisher_p:.5f}); inconsistent No: {non_buyers_eq_eff}+{non_buyers_gt_eff}")
    print(f"Community interaction p={int_p:.4f}")
    print(f"Next trial n/arm (45% vs 55%): {n_per_arm_45_55} (4 arms={n_per_arm_45_55*4})")


if __name__ == "__main__":
    main()
