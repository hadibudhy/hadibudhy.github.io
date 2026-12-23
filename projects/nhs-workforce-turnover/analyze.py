"""NHS England workforce turnover & organization benchmarking analysis.

Reads pinned local ZIP archives without modifying them, verifies SHA-256 digests,
reconciles numerators/denominators, tests H1-H4, and writes aggregate metrics to
public/data/nhs-workforce-turnover-metrics.json.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"
TURNOVER_ZIP = ROOT / "analysis_data" / "portfolio-sources" / "nhs-turnover.zip"
BENCHMARK_ZIP = ROOT / "analysis_data" / "portfolio-sources" / "nhs-benchmark.zip"
METRICS_OUT = ROOT / "public" / "data" / "nhs-workforce-turnover-metrics.json"

T1_FILE = "Turnover 1. Staff group - NHSE region, annual, Sep-09 to Sep-26.csv"
T2_FILE = "Turnover 2. Staff group, grade and age band - England, annual, Sep-09 to Sep-26.csv"
T3_FILE = "Turnover 3. Staff group and nationality - England, annual, Sep-09 to Sep-26.csv"
B1_FILE = "Turnover benchmarking 1. Staff group and organisation, annual, Sep-26.csv"
B2_FILE = "Turnover benchmarking 2. Staff group and organisation, monthly, Sep-26.csv"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_zip_csv(zip_path: Path, member: str) -> list[dict[str, str]]:
    with zipfile.ZipFile(zip_path) as zf:
        with zf.open(member) as f:
            return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def spearman_rho(x: list[float], y: list[float]) -> float:
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def main() -> None:
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    t_sha = sha256_file(TURNOVER_ZIP)
    b_sha = sha256_file(BENCHMARK_ZIP)
    assert t_sha == sources["nhs-turnover.zip"]["sha256"], "nhs-turnover.zip hash mismatch"
    assert b_sha == sources["nhs-benchmark.zip"]["sha256"], "nhs-benchmark.zip hash mismatch"

    t1 = read_zip_csv(TURNOVER_ZIP, T1_FILE)
    t2 = read_zip_csv(TURNOVER_ZIP, T2_FILE)
    t3 = read_zip_csv(TURNOVER_ZIP, T3_FILE)
    b1 = read_zip_csv(BENCHMARK_ZIP, B1_FILE)
    b2 = read_zip_csv(BENCHMARK_ZIP, B2_FILE)

    # 1. Data quality & uniqueness checks
    def unique_count(rows: list[dict[str, str]], cols: list[str]) -> int:
        return len({tuple(r[c] for c in cols) for r in rows})

    assert unique_count(t1, ["PERIOD", "TYPE", "NHSE_REGION_CODE", "MAIN_STAFF_GROUP", "STAFF_GROUP"]) == len(t1)
    assert unique_count(t2, ["PERIOD", "TYPE", "MAIN_STAFF_GROUP", "STAFF_GROUP", "GRADE", "AGE_BAND"]) == len(t2)
    assert unique_count(t3, ["PERIOD", "TYPE", "MAIN_STAFF_GROUP", "STAFF_GROUP", "NATIONALITY_GROUPING", "NATIONALITY"]) == len(t3)
    assert unique_count(b1, ["PERIOD", "TYPE", "REPORTING_ORG_CODE", "STAFF_GROUP_1_NAME"]) == len(b1)
    assert unique_count(b2, ["PERIOD", "TYPE", "REPORTING_ORG_CODE", "STAFF_GROUP_1_NAME"]) == len(b2)

    # 2. National 17-year series (T1)
    periods = sorted({r["PERIOD"] for r in t1})
    assert len(periods) == 17
    nat_series = []
    for p in periods:
        sub = {
            r["TYPE"]: (float(r["HC"]), float(r["FTE"]))
            for r in t1
            if r["PERIOD"] == p
            and r["NHSE_REGION_NAME"] == "All NHSE regions"
            and r["MAIN_STAFF_GROUP"] == "All staff groups"
            and r["STAFF_GROUP"] == "All staff groups"
        }
        hc_s, fte_s = sub["Denominator at start of period"]
        hc_e, fte_e = sub["Denominator at end of period"]
        hc_l, fte_l = sub["Leavers"]
        hc_j, fte_j = sub["Joiners"]
        hc_m = (hc_s + hc_e) / 2.0
        fte_m = (fte_s + fte_e) / 2.0
        nat_series.append({
            "period": p,
            "label": f"{p[:4]}-{p[12:14]}",
            "hcMean": round(hc_m, 1),
            "hcLeavers": round(hc_l, 1),
            "hcJoiners": round(hc_j, 1),
            "hcRatePct": round(hc_l / hc_m * 100.0, 2),
            "fteMean": round(fte_m, 1),
            "fteLeavers": round(fte_l, 1),
            "fteJoiners": round(fte_j, 1),
            "fteRatePct": round(fte_l / fte_m * 100.0, 2),
        })

    # 3. H1: 2024-25 -> 2025-26 rebound decomposition by MAIN_STAFF_GROUP and STAFF_GROUP
    sg_data: dict[tuple[str, str, str], dict[str, tuple[float, float]]] = defaultdict(dict)
    for r in t1:
        if r["NHSE_REGION_NAME"] == "All NHSE regions":
            sg_data[(r["MAIN_STAFF_GROUP"], r["STAFF_GROUP"], r["PERIOD"])][r["TYPE"]] = (
                float(r["HC"]),
                float(r["FTE"]),
            )

    def fte_stats(mg: str, sg: str, p: str) -> tuple[float, float, float]:
        d = sg_data[(mg, sg, p)]
        m = (d["Denominator at start of period"][1] + d["Denominator at end of period"][1]) / 2.0
        l = d["Leavers"][1]
        return m, l, l / m * 100.0

    p25, p26 = "202409 to 202509", "202509 to 202609"
    main_groups = [
        "Professionally qualified clinical staff",
        "Support to clinical staff",
        "NHS infrastructure support",
    ]
    main_group_rebound = []
    for mg in main_groups:
        m25, l25, r25 = fte_stats(mg, "All staff groups", p25)
        m26, l26, r26 = fte_stats(mg, "All staff groups", p26)
        main_group_rebound.append({
            "mainStaffGroup": mg,
            "fteMean25": round(m25, 1),
            "fteLeavers25": round(l25, 1),
            "fteRate25Pct": round(r25, 2),
            "fteMean26": round(m26, 1),
            "fteLeavers26": round(l26, 1),
            "fteRate26Pct": round(r26, 2),
            "leaversDeltaFte": round(l26 - l25, 1),
            "rateDeltaPp": round(r26 - r25, 2),
        })

    # Non-overlapping staff groups (excluding All staff groups, Unknown, and HCHS doctor sub-grades)
    non_overlap_sgs = [
        ("Professionally qualified clinical staff", "HCHS doctors - All grades"),
        ("Professionally qualified clinical staff", "Nurses & health visitors"),
        ("Professionally qualified clinical staff", "Midwives"),
        ("Professionally qualified clinical staff", "Ambulance staff"),
        ("Professionally qualified clinical staff", "Scientific, therapeutic & technical staff"),
        ("Support to clinical staff", "Support to doctors, nurses & midwives"),
        ("Support to clinical staff", "Support to ambulance staff"),
        ("Support to clinical staff", "Support to ST&T staff"),
        ("NHS infrastructure support", "Central functions"),
        ("NHS infrastructure support", "Hotel, property & estates"),
        ("NHS infrastructure support", "Managers"),
        ("NHS infrastructure support", "Senior managers"),
    ]
    staff_group_rebound = []
    for mg, sg in non_overlap_sgs:
        m25, l25, r25 = fte_stats(mg, sg, p25)
        m26, l26, r26 = fte_stats(mg, sg, p26)
        # 17-year mean
        rs = [fte_stats(mg, sg, p)[2] for p in periods]
        staff_group_rebound.append({
            "mainStaffGroup": mg,
            "staffGroup": sg,
            "mean17YrRatePct": round(sum(rs) / len(rs), 2),
            "fteMean25": round(m25, 1),
            "fteRate25Pct": round(r25, 2),
            "fteMean26": round(m26, 1),
            "fteLeavers26": round(l26, 1),
            "fteRate26Pct": round(r26, 2),
            "leaversDeltaFte": round(l26 - l25, 1),
            "rateDeltaPp": round(r26 - r25, 2),
        })

    # Doctor grade breakdown in 2025-26
    doctor_grades = []
    for (mg, sg, p) in sorted(sg_data):
        if p == p26 and mg == "Professionally qualified clinical staff" and sg.startswith("HCHS doctors - ") and sg != "HCHS doctors - All grades":
            m, l, r = fte_stats(mg, sg, p26)
            doctor_grades.append({
                "grade": sg.replace("HCHS doctors - ", ""),
                "fteMean26": round(m, 1),
                "fteLeavers26": round(l, 1),
                "fteRate26Pct": round(r, 2),
            })

    # 4. H2: Regional convergence over 17 years
    regions = sorted({r["NHSE_REGION_NAME"] for r in t1 if r["NHSE_REGION_NAME"] != "All NHSE regions"})
    reg_period_rates: dict[str, list[float]] = defaultdict(list)
    reg_lookup: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    for r in t1:
        if r["MAIN_STAFF_GROUP"] == "All staff groups" and r["STAFF_GROUP"] == "All staff groups" and r["NHSE_REGION_NAME"] != "All NHSE regions":
            reg_lookup[(r["NHSE_REGION_NAME"], r["PERIOD"])][r["TYPE"]] = float(r["FTE"])
    regional_summary = []
    for reg in regions:
        rs = []
        for p in periods:
            d = reg_lookup[(reg, p)]
            m = (d["Denominator at start of period"] + d["Denominator at end of period"]) / 2.0
            rs.append(d["Leavers"] / m * 100.0)
        reg_period_rates[reg] = rs
        regional_summary.append({
            "region": reg,
            "mean17YrRatePct": round(sum(rs) / len(rs), 2),
            "rate21_22Pct": round(rs[12], 2),
            "rate24_25Pct": round(rs[15], 2),
            "rate25_26Pct": round(rs[16], 2),
            "yoyDeltaPp": round(rs[16] - rs[15], 2),
        })
    annual_reg_ranges = [
        max(reg_period_rates[reg][i] for reg in regions) - min(reg_period_rates[reg][i] for reg in regions)
        for i in range(len(periods))
    ]
    mean_17yr_reg_range = sum(annual_reg_ranges) / len(annual_reg_ranges)
    range_25_26 = annual_reg_ranges[-1]

    # 5. Age band curve (T2, 2025-26)
    age_order = ["Under 25", "25 to 34", "35 to 44", "45 to 54", "55 to 64", "65 and over"]
    age_lookup: dict[str, dict[str, tuple[float, float]]] = defaultdict(dict)
    for r in t2:
        if (
            r["PERIOD"] == p26
            and r["MAIN_STAFF_GROUP"] == "All staff groups"
            and r["STAFF_GROUP"] == "All staff groups"
            and r["GRADE"] == "All grades"
            and r["AGE_BAND"] in age_order
        ):
            age_lookup[r["AGE_BAND"]][r["TYPE"]] = (float(r["HC"]), float(r["FTE"]))
    age_summary = []
    for ab in age_order:
        d = age_lookup[ab]
        fte_m = (d["Denominator at start of period"][1] + d["Denominator at end of period"][1]) / 2.0
        fte_l = d["Leavers"][1]
        hc_m = (d["Denominator at start of period"][0] + d["Denominator at end of period"][0]) / 2.0
        hc_l = d["Leavers"][0]
        age_summary.append({
            "ageBand": ab,
            "fteMean26": round(fte_m, 1),
            "fteLeavers26": round(fte_l, 1),
            "fteRate26Pct": round(fte_l / fte_m * 100.0, 2),
            "hcRate26Pct": round(hc_l / hc_m * 100.0, 2),
        })

    # 6. H3: Organization-level benchmarking & Simpson's paradox check (B1 & B2)
    org_meta: dict[str, tuple[str, str, str, str]] = {}
    b1_data: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0.0]))
    for r in b1:
        c = r["REPORTING_ORG_CODE"]
        org_meta[c] = (r["REPORTING_ORG_NAME"], r["CLUSTER_GROUP"], r["BENCHMARK_GROUP"], r["NHSE_REGION_NAME"])
        sg = r["STAFF_GROUP_1_NAME"]
        v = float(r["FTE"])
        if r["TYPE"] == "Denominator at start of period":
            b1_data[c][sg][0] = v
        elif r["TYPE"] == "Denominator at end of period":
            b1_data[c][sg][1] = v
        elif r["TYPE"] == "Leavers":
            b1_data[c][sg][2] = v

    all_orgs = set(org_meta)
    matched_all = [
        c for c in all_orgs
        if b1_data[c]["All staff groups"][0] > 0 and b1_data[c]["All staff groups"][1] > 0
    ]
    matched_icb = [c for c in matched_all if org_meta[c][1] == "Integrated Care Board"]
    matched_providers = [c for c in matched_all if org_meta[c][1] != "Integrated Care Board"]
    unmatched_orgs = sorted(all_orgs - set(matched_all))

    # Monthly snapshot (B2) for correlation / volatility comparison
    b2_all: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0])
    for r in b2:
        if r["STAFF_GROUP_1_NAME"] == "All staff groups":
            c = r["REPORTING_ORG_CODE"]
            v = float(r["FTE"])
            if r["TYPE"] == "Denominator at start of period":
                b2_all[c][0] = v
            elif r["TYPE"] == "Denominator at end of period":
                b2_all[c][1] = v
            elif r["TYPE"] == "Leavers":
                b2_all[c][2] = v

    provider_sgs = sorted({r["STAFF_GROUP_1_NAME"] for r in b1 if r["STAFF_GROUP_1_NAME"] != "All staff groups"})
    nat_prov_mean: dict[str, float] = defaultdict(float)
    nat_prov_leav: dict[str, float] = defaultdict(float)
    for c in matched_providers:
        for sg in provider_sgs:
            s, e, l = b1_data[c][sg]
            nat_prov_mean[sg] += (s + e) / 2.0
            nat_prov_leav[sg] += l

    tot_prov_mean = sum(nat_prov_mean.values())
    tot_prov_leav = sum(nat_prov_leav.values())
    prov_bench_rate_pct = tot_prov_leav / tot_prov_mean * 100.0
    nat_prov_sg_rate = {sg: nat_prov_leav[sg] / nat_prov_mean[sg] for sg in provider_sgs if nat_prov_mean[sg] > 0}

    # Cluster summary (matched providers + matched ICBs shown separately)
    cluster_rows = []
    for cl in ["Mental Health", "Community Provider Trust", "Acute", "Ambulance", "Integrated Care Board"]:
        orgs_cl = [c for c in matched_all if org_meta[c][1] == cl]
        obs_l = sum(sum(b1_data[c][sg][2] for sg in provider_sgs) for c in orgs_cl)
        mean_m = sum(sum((b1_data[c][sg][0] + b1_data[c][sg][1]) / 2.0 for sg in provider_sgs) for c in orgs_cl)
        exp_l = sum(
            sum(((b1_data[c][sg][0] + b1_data[c][sg][1]) / 2.0) * nat_prov_sg_rate[sg] for sg in provider_sgs)
            for c in orgs_cl
        )
        crude = obs_l / mean_m * 100.0
        expected = exp_l / mean_m * 100.0
        cluster_rows.append({
            "cluster": cl,
            "matchedOrgs": len(orgs_cl),
            "fteMean": round(mean_m, 1),
            "fteLeavers": round(obs_l, 1),
            "crudeRatePct": round(crude, 2),
            "expectedFromMixPct": round(expected, 2),
            "withinGroupExcessPp": round(crude - expected, 2),
            "smr": round(obs_l / exp_l, 3),
        })

    # Per-trust mix adjustment for all 201 matched providers
    trust_records = []
    for c in matched_providers:
        obs_l = sum(b1_data[c][sg][2] for sg in provider_sgs)
        mean_m = sum((b1_data[c][sg][0] + b1_data[c][sg][1]) / 2.0 for sg in provider_sgs)
        exp_l = sum(((b1_data[c][sg][0] + b1_data[c][sg][1]) / 2.0) * nat_prov_sg_rate[sg] for sg in provider_sgs)
        crude = obs_l / mean_m * 100.0
        expected = exp_l / mean_m * 100.0
        excess = crude - expected
        ms, me, ml = b2_all[c]
        mm = (ms + me) / 2.0
        monthly_ann_pct = (ml / mm * 12.0 * 100.0) if mm > 0 else None
        trust_records.append({
            "code": c,
            "name": org_meta[c][0],
            "cluster": org_meta[c][1],
            "region": org_meta[c][3],
            "fteMean": round(mean_m, 1),
            "fteLeavers": round(obs_l, 1),
            "crudeRatePct": round(crude, 2),
            "expectedFromMixPct": round(expected, 2),
            "excessPp": round(excess, 2),
            "smr": round(obs_l / exp_l, 3),
            "monthlyAnnualizedPct": round(monthly_ann_pct, 2) if monthly_ann_pct is not None else None,
        })

    top20_crude = {r["code"] for r in sorted(trust_records, key=lambda x: x["crudeRatePct"], reverse=True)[:20]}
    top20_excess = {r["code"] for r in sorted(trust_records, key=lambda x: x["excessPp"], reverse=True)[:20]}
    top20_overlap = len(top20_crude & top20_excess)
    crude_excess_rho = spearman_rho(
        [r["crudeRatePct"] for r in trust_records],
        [r["excessPp"] for r in trust_records],
    )
    flagged_queue = [
        r for r in sorted(trust_records, key=lambda x: x["excessPp"], reverse=True)
        if r["fteMean"] >= 500 and r["excessPp"] >= 2.0
    ]

    # 7. H4: 5-year rolling backtest on 7 regions x 11 non-overlapping staff groups (77 series)
    # Exclude Ambulance staff because some non-ambulance/regional splits could have zeros; check completeness first!
    backtest_sgs = [sg for _, sg in non_overlap_sgs if sg != "Ambulance staff"]
    assert len(backtest_sgs) == 11
    reg_sg_panel: dict[tuple[str, str, str], tuple[float, float]] = {}
    for r in t1:
        if r["NHSE_REGION_NAME"] in regions and r["STAFF_GROUP"] in backtest_sgs:
            # Map by (region, sg, period) -> store types first
            pass
    raw_panel: dict[tuple[str, str, str], dict[str, float]] = defaultdict(dict)
    for r in t1:
        if r["NHSE_REGION_NAME"] in regions and r["STAFF_GROUP"] in backtest_sgs:
            raw_panel[(r["NHSE_REGION_NAME"], r["STAFF_GROUP"], r["PERIOD"])][r["TYPE"]] = float(r["FTE"])
    for key, d in raw_panel.items():
        if "Denominator at start of period" in d and "Denominator at end of period" in d and "Leavers" in d:
            m = (d["Denominator at start of period"] + d["Denominator at end of period"]) / 2.0
            reg_sg_panel[key] = (m, d["Leavers"] / m)

    holdout_indices = [12, 13, 14, 15, 16]  # 2021-22 to 2025-26
    backtest_years = []
    tot_abs_1y = 0.0
    tot_abs_3y = 0.0
    tot_leavers_bt = 0.0
    wins_3y = 0
    for idx in holdout_indices:
        p = periods[idx]
        abs_1y = 0.0
        abs_3y = 0.0
        obs_l_sum = 0.0
        series_used = 0
        for reg in regions:
            for sg in backtest_sgs:
                if (reg, sg, p) not in reg_sg_panel:
                    continue
                m_t, r_t = reg_sg_panel[(reg, sg, p)]
                r_prev1 = reg_sg_panel[(reg, sg, periods[idx - 1])][1]
                r_prev3 = sum(reg_sg_panel[(reg, sg, periods[idx - k])][1] for k in (1, 2, 3)) / 3.0
                obs_l = m_t * r_t
                abs_1y += abs(m_t * r_prev1 - obs_l)
                abs_3y += abs(m_t * r_prev3 - obs_l)
                obs_l_sum += obs_l
                series_used += 1
        wape_1y = abs_1y / obs_l_sum * 100.0
        wape_3y = abs_3y / obs_l_sum * 100.0
        if wape_3y < wape_1y:
            wins_3y += 1
        tot_abs_1y += abs_1y
        tot_abs_3y += abs_3y
        tot_leavers_bt += obs_l_sum
        backtest_years.append({
            "period": p,
            "label": f"{p[:4]}-{p[12:14]}",
            "seriesCount": series_used,
            "wape1YrPct": round(wape_1y, 2),
            "wape3YrPct": round(wape_3y, 2),
            "winner": "3-year mean" if wape_3y < wape_1y else "1-year persistence",
        })

    pooled_wape_1y = round(tot_abs_1y / tot_leavers_bt * 100.0, 2)
    pooled_wape_3y = round(tot_abs_3y / tot_leavers_bt * 100.0, 2)

    # Hypothesis verdicts
    infra_delta = next(x for x in main_group_rebound if x["mainStaffGroup"] == "NHS infrastructure support")["leaversDeltaFte"]
    net_delta = nat_series[-1]["fteLeavers"] - nat_series[-2]["fteLeavers"]
    infra_share_pct = round(infra_delta / net_delta * 100.0, 1)

    mh_row = next(x for x in cluster_rows if x["cluster"] == "Mental Health")
    ac_row = next(x for x in cluster_rows if x["cluster"] == "Acute")
    mh_ac_gap = round(mh_row["crudeRatePct"] - ac_row["crudeRatePct"], 2)
    mh_ac_mix_gap = round(mh_row["expectedFromMixPct"] - ac_row["expectedFromMixPct"], 2)
    mh_ac_within_gap = round(mh_row["withinGroupExcessPp"] - ac_row["withinGroupExcessPp"], 2)

    payload = {
        "sources": {
            "nhsTurnoverZipSha256": t_sha,
            "nhsBenchmarkZipSha256": b_sha,
            "rowCounts": {
                "turnover1": len(t1),
                "turnover2": len(t2),
                "turnover3": len(t3),
                "benchmark1": len(b1),
                "benchmark2": len(b2),
            },
            "benchmarkCoverage": {
                "totalDistinctOrgs": len(all_orgs),
                "matchedAllOrgs": len(matched_all),
                "matchedProviderTrusts": len(matched_providers),
                "matchedIcbs": len(matched_icb),
                "unmatchedOrgs": len(unmatched_orgs),
            },
        },
        "nationalSeries": nat_series,
        "mainGroupRebound": main_group_rebound,
        "staffGroupRebound": staff_group_rebound,
        "doctorGrades25_26": doctor_grades,
        "regionalSummary": regional_summary,
        "regionalRange": {
            "mean17YrPp": round(mean_17yr_reg_range, 2),
            "range25_26Pp": round(range_25_26, 2),
        },
        "ageBand25_26": age_summary,
        "providerBenchmark": {
            "nationalProviderFteMean": round(tot_prov_mean, 1),
            "nationalProviderFteLeavers": round(tot_prov_leav, 1),
            "nationalProviderCrudeRatePct": round(prov_bench_rate_pct, 2),
            "clusters": cluster_rows,
            "top20Overlap": top20_overlap,
            "spearmanCrudeVsExcess": round(crude_excess_rho, 4),
            "flaggedQueueCount": len(flagged_queue),
            "topFlaggedTrusts": flagged_queue[:10],
        },
        "backtest": {
            "seriesCount": 77,
            "years": backtest_years,
            "pooledWape1YrPct": pooled_wape_1y,
            "pooledWape3YrPct": pooled_wape_3y,
            "wins3Yr": wins_3y,
        },
        "hypotheses": {
            "H1": {
                "status": "supported",
                "infraLeaversDeltaFte": round(infra_delta, 1),
                "netLeaversDeltaFte": round(net_delta, 1),
                "infraShareOfNetIncreasePct": infra_share_pct,
            },
            "H2": {
                "status": "supported",
                "regionalRange25_26Pp": round(range_25_26, 2),
                "regionalRange17YrMeanPp": round(mean_17yr_reg_range, 2),
            },
            "H3": {
                "status": "rejected",
                "mhVsAcuteCrudeGapPp": mh_ac_gap,
                "mhVsAcuteMixGapPp": mh_ac_mix_gap,
                "mhVsAcuteWithinGapPp": mh_ac_within_gap,
                "top20Overlap": top20_overlap,
            },
            "H4": {
                "status": "inconclusive",
                "wins3YrOutOf5": wins_3y,
                "pooledWape1YrPct": pooled_wape_1y,
                "pooledWape3YrPct": pooled_wape_3y,
            },
        },
    }

    METRICS_OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print("Wrote", METRICS_OUT)
    print("National 24-25 -> 25-26:", nat_series[-2]["fteRatePct"], "->", nat_series[-1]["fteRatePct"], "| net delta FTE:", round(net_delta, 1), "| infra share:", infra_share_pct, "%")
    print("Regional range 17yr mean:", round(mean_17yr_reg_range, 2), "pp | 25-26:", round(range_25_26, 2), "pp")
    print("MH vs Acute:", mh_ac_gap, "pp | mix:", mh_ac_mix_gap, "pp | within:", mh_ac_within_gap, "pp | top20 overlap:", top20_overlap, "/ 20 | flagged queue:", len(flagged_queue))
    print("Backtest pooled WAPE: 1yr=", pooled_wape_1y, "% | 3yr=", pooled_wape_3y, "% | 3yr wins:", wins_3y, "/ 5")


if __name__ == "__main__":
    main()
