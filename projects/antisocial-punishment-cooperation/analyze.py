"""Reproducible analysis of Herrmann, Thoni & Gachter (2008) Public Goods Games."""

from __future__ import annotations

import hashlib
import json
import math
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "analysis_data" / "raw"
RAW_ZIP = RAW_DIR / "herrmann_thoeni_gaechter_2008.zip"
RAW_CSV = RAW_DIR / "herrmann_thoeni_gaechter_2008.csv"
ZENODO_ZIP_URL = "https://zenodo.org/api/records/4969858/files/HerrmannThoeniGaechter.zip/content"
METRICS_PATH = REPO_ROOT / "public" / "data" / "antisocial-punishment-cooperation-metrics.json"

RNG_SEED = 20261225
N_BOOT = 2000

CIVIC_CITIES = {
    "Boston", "Copenhagen", "Melbourne", "Nottingham", "Zurich",
    "St. Gallen", "Seoul", "Chengdu", "Bonn",
}
RETALIATORY_CITIES = {
    "Minsk", "Istanbul", "Dnipropetrovs'k", "Samara", "Riyadh", "Athens", "Muscat",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_raw_data() -> dict[str, Any]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not RAW_ZIP.is_file():
        req = urllib.request.Request(ZENODO_ZIP_URL, headers={"User-Agent": "Mozilla/5.0 portfolio-analysis"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            RAW_ZIP.write_bytes(resp.read())
    if not RAW_CSV.is_file():
        with zipfile.ZipFile(RAW_ZIP) as zf:
            RAW_CSV.write_bytes(zf.read("HerrmannThoeniGaechterDATA.csv"))
    return {
        "name": "Herrmann, Thoni & Gachter (2008) — Antisocial Punishment Across Societies",
        "citation": "Science 319(5868), 1362-1367 (2008), doi:10.1126/science.1153808",
        "archive_url": "https://zenodo.org/records/4969858",
        "download_url": ZENODO_ZIP_URL,
        "dryad_origin": "https://doi.org/10.5061/dryad.87301",
        "license": "CC0-1.0",
        "zip_file": RAW_ZIP.name,
        "zip_bytes": RAW_ZIP.stat().st_size,
        "zip_sha256": sha256_file(RAW_ZIP),
        "csv_file": RAW_CSV.name,
        "csv_bytes": RAW_CSV.stat().st_size,
        "csv_sha256": sha256_file(RAW_CSV),
    }


def classify_dyad(sender_contrib: float, other_contrib: float) -> str:
    """Antisocial targets peers who contributed >= sender; prosocial targets < sender."""
    return "antisocial" if other_contrib >= sender_contrib else "prosocial"


def assign_archetype(mean_contrib: float, mean_pro_pun: float, mean_anti_pun: float) -> str:
    """Transparent MECE behavioral archetypes at participant level in P-experiment."""
    if mean_anti_pun >= 0.15:
        return "Antisocial Retaliator"
    if mean_contrib >= 14.0 and mean_pro_pun > 0.0:
        return "Prosocial Enforcer"
    if mean_contrib >= 14.0:
        return "Civic Cooperator"
    return "Passive / Opportunistic"


def cluster_bootstrap_mean(
    values: np.ndarray,
    clusters: np.ndarray,
    n_boot: int = N_BOOT,
    seed: int = RNG_SEED,
) -> dict[str, float]:
    """Cluster bootstrap 95% CI resampling independent matching groups."""
    rng = np.random.default_rng(seed)
    uniq, inv = np.unique(clusters, return_inverse=True)
    n_cl = len(uniq)
    cl_sums = np.bincount(inv, weights=values, minlength=n_cl)
    cl_cnts = np.bincount(inv, minlength=n_cl).astype(float)
    point = float(cl_sums.sum() / cl_cnts.sum())
    idx = rng.integers(0, n_cl, size=(n_boot, n_cl))
    boot_means = cl_sums[idx].sum(axis=1) / cl_cnts[idx].sum(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return {"mean": round(point, 4), "ci_low": round(float(lo), 4), "ci_high": round(float(hi), 4)}


def cluster_bootstrap_diff(
    a_vals: np.ndarray,
    a_cl: np.ndarray,
    b_vals: np.ndarray,
    b_cl: np.ndarray,
    n_boot: int = N_BOOT,
    seed: int = RNG_SEED,
) -> dict[str, float]:
    """Bootstrap difference of means (A - B) using cluster resampling on common cluster ids."""
    rng = np.random.default_rng(seed)
    all_cl = np.unique(np.concatenate([a_cl, b_cl]))
    n_cl = len(all_cl)
    cl_map = {c: i for i, c in enumerate(all_cl)}
    a_idx = np.array([cl_map[c] for c in a_cl])
    b_idx = np.array([cl_map[c] for c in b_cl])
    a_sum = np.bincount(a_idx, weights=a_vals, minlength=n_cl)
    a_cnt = np.bincount(a_idx, minlength=n_cl).astype(float)
    b_sum = np.bincount(b_idx, weights=b_vals, minlength=n_cl)
    b_cnt = np.bincount(b_idx, minlength=n_cl).astype(float)
    point = float(a_sum.sum() / a_cnt.sum() - b_sum.sum() / b_cnt.sum())
    draw = rng.integers(0, n_cl, size=(n_boot, n_cl))
    diffs = (a_sum[draw].sum(axis=1) / np.maximum(a_cnt[draw].sum(axis=1), 1.0)) - (
        b_sum[draw].sum(axis=1) / np.maximum(b_cnt[draw].sum(axis=1), 1.0)
    )
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    # Two-sided bootstrap p-value under shift around 0
    p_two = float(2.0 * min((diffs <= 0).mean(), (diffs >= 0).mean()))
    return {
        "diff": round(point, 4),
        "ci_low": round(float(lo), 4),
        "ci_high": round(float(hi), 4),
        "boot_p_two_sided": round(min(p_two, 1.0), 4),
    }


def ols_cluster_se(
    y: np.ndarray,
    X: np.ndarray,
    clusters: np.ndarray,
    col_names: list[str],
) -> dict[str, dict[str, float]]:
    """Pure-NumPy OLS with CR1 matching-group cluster-robust standard errors."""
    n, k = X.shape
    xtx_inv = np.linalg.pinv(X.T @ X)
    beta = xtx_inv @ (X.T @ y)
    resid = y - X @ beta

    uniq, inv = np.unique(clusters, return_inverse=True)
    g = len(uniq)
    meat = np.zeros((k, k), dtype=float)
    for ci in range(g):
        mask = inv == ci
        score = X[mask].T @ resid[mask]
        meat += np.outer(score, score)
    # CR1 finite-sample adjustment
    dof = (g / max(g - 1, 1)) * ((n - 1) / max(n - k, 1))
    vcov = dof * (xtx_inv @ meat @ xtx_inv)
    se = np.sqrt(np.maximum(np.diag(vcov), 0.0))

    out: dict[str, dict[str, float]] = {}
    for j, name in enumerate(col_names):
        t_stat = float(beta[j] / se[j]) if se[j] > 0 else 0.0
        # Normal approximation p-value for large cluster count (g >= 140)
        p_approx = math.erfc(abs(t_stat) / math.sqrt(2.0))
        out[name] = {
            "coef": round(float(beta[j]), 4),
            "cluster_se": round(float(se[j]), 4),
            "t_stat": round(t_stat, 2),
            "ci_low": round(float(beta[j] - 1.96 * se[j]), 4),
            "ci_high": round(float(beta[j] + 1.96 * se[j]), 4),
            "p_value_approx": round(p_approx, 6),
        }
    return out


def spearman_and_pearson(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    mask = np.isfinite(x) & np.isfinite(y)
    xv, yv = x[mask], y[mask]
    n = len(xv)
    r_p = float(np.corrcoef(xv, yv)[0, 1])
    rx = pd.Series(xv).rank().to_numpy()
    ry = pd.Series(yv).rank().to_numpy()
    r_s = float(np.corrcoef(rx, ry)[0, 1])
    return {"n": int(n), "pearson_r": round(r_p, 4), "spearman_rho": round(r_s, 4)}


def kmeans_stability(X: np.ndarray, k: int = 4, seed: int = RNG_SEED) -> dict[str, Any]:
    """Pure-NumPy standardized K-Means (k=4) silhouette sanity check."""
    rng = np.random.default_rng(seed)
    mu = X.mean(axis=0)
    sd = np.where(X.std(axis=0) > 0, X.std(axis=0), 1.0)
    Z = (X - mu) / sd
    centers = Z[rng.choice(len(Z), size=k, replace=False)]
    labels = np.zeros(len(Z), dtype=int)
    for _ in range(50):
        dists = np.linalg.norm(Z[:, None, :] - centers[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            if np.any(labels == j):
                centers[j] = Z[labels == j].mean(axis=0)
    # Approximate silhouette on full sample (n=1120 -> fast 1120x1120 matrix)
    dmat = np.linalg.norm(Z[:, None, :] - Z[None, :, :], axis=2)
    sil = np.zeros(len(Z))
    for i in range(len(Z)):
        own = labels == labels[i]
        a = dmat[i, own].sum() / max(own.sum() - 1, 1)
        b = min(dmat[i, labels == j].mean() for j in range(k) if j != labels[i] and np.any(labels == j))
        sil[i] = (b - a) / max(a, b, 1e-9)
    return {
        "k": k,
        "mean_silhouette": round(float(sil.mean()), 4),
        "cluster_sizes": [int((labels == j).sum()) for j in range(k)],
        "labels": labels,
    }


def main() -> None:
    source = ensure_raw_data()
    raw = pd.read_csv(RAW_CSV, skiprows=3, encoding="utf-8-sig").dropna(axis=1, how="all")
    assert raw.shape == (65880, 22), f"Unexpected raw shape: {raw.shape}"

    # Verify exact dyadic balance: 3 peer dyads per player-period
    dyad_sizes = raw.groupby(["subjectid", "p", "period"]).size()
    assert set(dyad_sizes.unique()) == {3}

    null_counts = {k: int(v) for k, v in raw.isna().sum().items() if v > 0}
    muscat_civic_nulls = int(raw.loc[raw["city"] == "Muscat", "civic"].isna().sum())

    # Collapse to player-period level (21,960 rows)
    pp = (
        raw.groupby(
            ["city", "sessionid", "mgroupid", "groupid", "subjectid", "p", "secseq", "period"],
            as_index=False,
        )
        .agg(
            contrib=("senderscontribution", "first"),
            others_sum=("otherscontribution", "sum"),
            pun_sent=("punishment", "sum"),
            pun_rec=("recpun", "first"),
            civic=("civic", "first"),
            ruleoflaw=("ruleoflaw", "first"),
            female=("female", "first"),
            age=("age", "first"),
        )
    )
    pp.loc[pp["p"] == "N-experiment", ["pun_sent", "pun_rec"]] = 0.0
    pp["gross_payoff"] = 20.0 - pp["contrib"] + 0.4 * (pp["contrib"] + pp["others_sum"])
    pp["net_payoff"] = pp["gross_payoff"] - pp["pun_sent"] - 3.0 * pp["pun_rec"]
    pp["regime"] = np.where(pp["city"].isin(CIVIC_CITIES), "Civic (9 cities)", "Retaliatory (7 cities)")

    # Dyad-level classification in P-experiment
    p_dyad = raw[raw["p"] == "P-experiment"].copy()
    p_dyad["pun_type"] = np.where(
        p_dyad["otherscontribution"] >= p_dyad["senderscontribution"], "antisocial", "prosocial"
    )
    p_dyad["regime"] = np.where(p_dyad["city"].isin(CIVIC_CITIES), "Civic (9 cities)", "Retaliatory (7 cities)")

    # Within-subject identification check
    exps_per_subj = pp.groupby("subjectid")["p"].nunique()
    matched_ids = set(exps_per_subj[exps_per_subj == 2].index)
    only_p_count = int((exps_per_subj == 1).sum())
    pp_matched = pp[pp["subjectid"].isin(matched_ids)].copy()

    # Global N vs P summary + matching-group cluster bootstrap
    gn = pp[pp["p"] == "N-experiment"]
    gp = pp[pp["p"] == "P-experiment"]
    contrib_diff = cluster_bootstrap_diff(
        gp["contrib"].to_numpy(), gp["mgroupid"].to_numpy(),
        gn["contrib"].to_numpy(), gn["mgroupid"].to_numpy(),
    )
    payoff_diff = cluster_bootstrap_diff(
        gp["net_payoff"].to_numpy(), gp["mgroupid"].to_numpy(),
        gn["net_payoff"].to_numpy(), gn["mgroupid"].to_numpy(),
    )

    gn_m = pp_matched[pp_matched["p"] == "N-experiment"]
    gp_m = pp_matched[pp_matched["p"] == "P-experiment"]
    matched_contrib_diff = cluster_bootstrap_diff(
        gp_m["contrib"].to_numpy(), gp_m["mgroupid"].to_numpy(),
        gn_m["contrib"].to_numpy(), gn_m["mgroupid"].to_numpy(),
    )
    matched_payoff_diff = cluster_bootstrap_diff(
        gp_m["net_payoff"].to_numpy(), gp_m["mgroupid"].to_numpy(),
        gn_m["net_payoff"].to_numpy(), gn_m["mgroupid"].to_numpy(),
    )

    # Sequence order sensitivity (secseq=0 vs secseq=1)
    order_check = []
    for p_val in ("N-experiment", "P-experiment"):
        for sq in (0, 1):
            sub = pp[(pp["p"] == p_val) & (pp["secseq"] == sq)]
            order_check.append({
                "experiment": p_val,
                "secseq": int(sq),
                "player_periods": int(len(sub)),
                "mean_contrib": round(float(sub["contrib"].mean()), 2),
                "mean_net_payoff": round(float(sub["net_payoff"].mean()), 2),
            })

    # City-level table (16 societies)
    city_rows: list[dict[str, Any]] = []
    for city, g in pp.groupby("city"):
        cn = g[g["p"] == "N-experiment"]
        cp = g[g["p"] == "P-experiment"]
        ce = cp[cp["period"] <= 5]["net_payoff"].mean() - cn[cn["period"] <= 5]["net_payoff"].mean()
        cl = cp[cp["period"] >= 6]["net_payoff"].mean() - cn[cn["period"] >= 6]["net_payoff"].mean()
        c10 = cp[cp["period"] == 10]["net_payoff"].mean() - cn[cn["period"] == 10]["net_payoff"].mean()

        cd = p_dyad[p_dyad["city"] == city]
        anti_sum = float(cd.loc[cd["pun_type"] == "antisocial", "punishment"].sum())
        pro_sum = float(cd.loc[cd["pun_type"] == "prosocial", "punishment"].sum())
        anti_mean = float(cd.loc[cd["pun_type"] == "antisocial", "punishment"].mean())
        pro_mean = float(cd.loc[cd["pun_type"] == "prosocial", "punishment"].mean())
        civic_val = g["civic"].iloc[0]

        n_subj = int(g["subjectid"].nunique())
        # Deadweight loss = 1 cost to punisher + 3 cost to receiver = 4 * tokens sent
        city_rows.append({
            "city": str(city),
            "regime": "Civic" if city in CIVIC_CITIES else "Retaliatory",
            "subjects": n_subj,
            "n_contrib": round(float(cn["contrib"].mean()), 2),
            "p_contrib": round(float(cp["contrib"].mean()), 2),
            "contrib_gain": round(float(cp["contrib"].mean() - cn["contrib"].mean()), 2),
            "n_payoff": round(float(cn["net_payoff"].mean()), 2),
            "p_payoff": round(float(cp["net_payoff"].mean()), 2),
            "payoff_gain": round(float(cp["net_payoff"].mean() - cn["net_payoff"].mean()), 2),
            "early_payoff_gain": round(float(ce), 2),
            "late_payoff_gain": round(float(cl), 2),
            "final_period_gain": round(float(c10), 2),
            "pro_pun_mean": round(pro_mean, 3),
            "anti_pun_mean": round(anti_mean, 3),
            "anti_pun_share_pct": round(100.0 * anti_sum / max(anti_sum + pro_sum, 1e-9), 1),
            "anti_dwl_tokens": round(4.0 * anti_sum, 1),
            "pro_dwl_tokens": round(4.0 * pro_sum, 1),
            "anti_dwl_per_player_round": round((4.0 * anti_sum) / len(cp), 2),
            "pro_dwl_per_player_round": round((4.0 * pro_sum) / len(cp), 2),
            "civic_norms": round(float(civic_val), 2) if pd.notna(civic_val) else None,
            "rule_of_law": round(float(g["ruleoflaw"].iloc[0]), 2),
        })
    city_rows.sort(key=lambda r: r["payoff_gain"], reverse=True)
    cdf = pd.DataFrame(city_rows)

    # Cross-societal correlations
    correlations = {
        "anti_pun_vs_payoff_gain": spearman_and_pearson(cdf["anti_pun_mean"].to_numpy(), cdf["payoff_gain"].to_numpy()),
        "rule_of_law_vs_anti_pun": spearman_and_pearson(cdf["rule_of_law"].to_numpy(), cdf["anti_pun_mean"].to_numpy()),
        "rule_of_law_vs_payoff_gain": spearman_and_pearson(cdf["rule_of_law"].to_numpy(), cdf["payoff_gain"].to_numpy()),
        "civic_norms_vs_anti_pun": spearman_and_pearson(
            cdf["civic_norms"].to_numpy(dtype=float), cdf["anti_pun_mean"].to_numpy()
        ),
        "civic_norms_vs_payoff_gain": spearman_and_pearson(
            cdf["civic_norms"].to_numpy(dtype=float), cdf["payoff_gain"].to_numpy()
        ),
    }

    # Period-by-period trajectories by regime
    period_traj = []
    for regime in ("Civic (9 cities)", "Retaliatory (7 cities)"):
        for exp in ("N-experiment", "P-experiment"):
            sub = pp[(pp["regime"] == regime) & (pp["p"] == exp)]
            for per in range(1, 11):
                s = sub[sub["period"] == per]
                period_traj.append({
                    "regime": regime,
                    "experiment": exp,
                    "period": int(per),
                    "mean_contrib": round(float(s["contrib"].mean()), 2),
                    "mean_net_payoff": round(float(s["net_payoff"].mean()), 2),
                    "mean_pun_sent": round(float(s["pun_sent"].mean()), 2),
                })

    # Dynamic t -> t+1 behavioral transition analysis in P-experiment
    p_pp = gp.copy().sort_values(["subjectid", "period"])
    p_pp["others_mean"] = p_pp["others_sum"] / 3.0
    p_pp["is_cooperator"] = p_pp["contrib"] >= p_pp["others_mean"]
    p_pp["got_punished"] = p_pp["pun_rec"] > 0
    p_pp["next_contrib"] = p_pp.groupby("subjectid")["contrib"].shift(-1)
    p_pp["next_pun_sent"] = p_pp.groupby("subjectid")["pun_sent"].shift(-1)
    p_pp["delta_contrib"] = p_pp["next_contrib"] - p_pp["contrib"]
    trans = p_pp.dropna(subset=["next_contrib"]).copy()

    cells = []
    for is_coop in (False, True):
        for got_pun in (False, True):
            sub = trans[(trans["is_cooperator"] == is_coop) & (trans["got_punished"] == got_pun)]
            dc = cluster_bootstrap_mean(sub["delta_contrib"].to_numpy(), sub["mgroupid"].to_numpy())
            np_ = cluster_bootstrap_mean(sub["next_pun_sent"].to_numpy(), sub["mgroupid"].to_numpy())
            cells.append({
                "role": "Cooperator (>= others avg)" if is_coop else "Free-rider (< others avg)",
                "punished": bool(got_pun),
                "transitions": int(len(sub)),
                "delta_contrib": dc,
                "next_pun_sent": np_,
            })

    # Cluster-robust OLS on delta_contrib and next_pun_sent (controls: period, others_mean, city FE, secseq)
    trans["got_pun_num"] = trans["got_punished"].astype(float)
    trans["coop_num"] = trans["is_cooperator"].astype(float)
    trans["coop_x_pun"] = trans["coop_num"] * trans["got_pun_num"]
    city_dummies = pd.get_dummies(trans["city"], drop_first=True, dtype=float)
    design_df = pd.concat(
        [
            pd.Series(1.0, index=trans.index, name="intercept"),
            trans[["got_pun_num", "coop_num", "coop_x_pun", "period", "others_mean", "secseq"]],
            city_dummies,
        ],
        axis=1,
    )
    ols_dc = ols_cluster_se(
        trans["delta_contrib"].to_numpy(),
        design_df.to_numpy(dtype=float),
        trans["mgroupid"].to_numpy(),
        list(design_df.columns),
    )
    ols_retaliate = ols_cluster_se(
        trans["next_pun_sent"].to_numpy(),
        design_df.to_numpy(dtype=float),
        trans["mgroupid"].to_numpy(),
        list(design_df.columns),
    )

    # Participant-level MECE behavioral archetypes in P-experiment (1,120 subjects)
    dyad_subj = (
        p_dyad.groupby(["subjectid", "city", "regime"], as_index=False)
        .agg(
            mean_contrib=("senderscontribution", "mean"),
            anti_pun_mean=("punishment", lambda s: float(s[p_dyad.loc[s.index, "pun_type"] == "antisocial"].mean()) if (p_dyad.loc[s.index, "pun_type"] == "antisocial").any() else 0.0),
            pro_pun_mean=("punishment", lambda s: float(s[p_dyad.loc[s.index, "pun_type"] == "prosocial"].mean()) if (p_dyad.loc[s.index, "pun_type"] == "prosocial").any() else 0.0),
            total_pun=("punishment", "sum"),
        )
    )
    dyad_subj["archetype"] = [
        assign_archetype(r.mean_contrib, r.pro_pun_mean, r.anti_pun_mean)
        for r in dyad_subj.itertuples(index=False)
    ]
    assert len(dyad_subj) == 1120

    km = kmeans_stability(dyad_subj[["mean_contrib", "pro_pun_mean", "anti_pun_mean"]].to_numpy(dtype=float), k=4)
    archetype_summary = []
    for arch in ("Civic Cooperator", "Prosocial Enforcer", "Antisocial Retaliator", "Passive / Opportunistic"):
        sub = dyad_subj[dyad_subj["archetype"] == arch]
        civic_n = int((sub["regime"] == "Civic (9 cities)").sum())
        retal_n = int((sub["regime"] == "Retaliatory (7 cities)").sum())
        archetype_summary.append({
            "archetype": arch,
            "subjects": int(len(sub)),
            "share_pct": round(100.0 * len(sub) / len(dyad_subj), 2),
            "mean_contrib": round(float(sub["mean_contrib"].mean()), 2),
            "mean_pro_pun": round(float(sub["pro_pun_mean"].mean()), 3),
            "mean_anti_pun": round(float(sub["anti_pun_mean"].mean()), 3),
            "civic_share_pct": round(100.0 * civic_n / int((dyad_subj["regime"] == "Civic (9 cities)").sum()), 1),
            "retaliatory_share_pct": round(100.0 * retal_n / int((dyad_subj["regime"] == "Retaliatory (7 cities)").sum()), 1),
        })

    # Exact accounting deadweight loss decomposition + counterfactual institutional rule
    total_anti_tokens = float(p_dyad.loc[p_dyad["pun_type"] == "antisocial", "punishment"].sum())
    total_pro_tokens = float(p_dyad.loc[p_dyad["pun_type"] == "prosocial", "punishment"].sum())
    total_anti_dwl = 4.0 * total_anti_tokens
    total_pro_dwl = 4.0 * total_pro_tokens

    counterfactual_regimes = []
    for regime in ("Civic (9 cities)", "Retaliatory (7 cities)"):
        rn = gn[gn["regime"] == regime]
        rp = gp[gp["regime"] == regime]
        rd = p_dyad[p_dyad["regime"] == regime]
        anti_dwl_pr = 4.0 * float(rd.loc[rd["pun_type"] == "antisocial", "punishment"].sum()) / len(rp)
        pro_dwl_pr = 4.0 * float(rd.loc[rd["pun_type"] == "prosocial", "punishment"].sum()) / len(rp)
        p_actual = float(rp["net_payoff"].mean())
        n_actual = float(rn["net_payoff"].mean())
        # Pure accounting bound: zero antisocial punishment sent/received, holding contributions fixed.
        p_no_anti_accounting = p_actual + anti_dwl_pr
        counterfactual_regimes.append({
            "regime": regime,
            "n_payoff": round(n_actual, 2),
            "p_actual_payoff": round(p_actual, 2),
            "anti_dwl_per_player_round": round(anti_dwl_pr, 2),
            "pro_dwl_per_player_round": round(pro_dwl_pr, 2),
            "p_no_anti_accounting_payoff": round(p_no_anti_accounting, 2),
            "gain_vs_n_actual": round(p_actual - n_actual, 2),
            "gain_vs_n_no_anti_accounting": round(p_no_anti_accounting - n_actual, 2),
        })

    # Period-specific welfare summary
    horizon_summary = []
    for label, lo, hi in [("Early (1-5)", 1, 5), ("Late (6-10)", 6, 10), ("Final (10)", 10, 10)]:
        sub = pp[(pp["period"] >= lo) & (pp["period"] <= hi)]
        piv = sub.groupby(["city", "p"])["net_payoff"].mean().unstack()
        g_series = piv["P-experiment"] - piv["N-experiment"]
        horizon_summary.append({
            "window": label,
            "cities_p_beats_n": int((g_series > 0).sum()),
            "median_gain": round(float(g_series.median()), 2),
            "mean_gain": round(float(g_series.mean()), 2),
        })

    metrics = {
        "caseId": "antisocial-punishment-cooperation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": source,
        "audit": {
            "dyadic_rows": int(len(raw)),
            "columns": int(raw.shape[1]),
            "player_periods": int(len(pp)),
            "subjects_total": int(pp["subjectid"].nunique()),
            "subjects_matched_both": int(len(matched_ids)),
            "subjects_only_p_zurich": only_p_count,
            "groups": int(pp["groupid"].nunique()),
            "matching_groups": int(pp["mgroupid"].nunique()),
            "cities": int(pp["city"].nunique()),
            "n_experiment_dyads": int((raw["p"] == "N-experiment").sum()),
            "p_experiment_dyads": int((raw["p"] == "P-experiment").sum()),
            "muscat_civic_null_dyads": muscat_civic_nulls,
            "null_counts": null_counts,
        },
        "game_parameters": {
            "endowment_tokens": 20,
            "group_size": 4,
            "mpcr": 0.4,
            "nash_no_pun_contrib": 0,
            "nash_no_pun_payoff": 20.0,
            "social_opt_contrib": 20,
            "social_opt_payoff": 32.0,
            "punisher_cost_per_token": 1.0,
            "target_penalty_per_token": 3.0,
            "deadweight_multiplier": 4.0,
        },
        "headline": {
            "n_mean_contrib": round(float(gn["contrib"].mean()), 2),
            "p_mean_contrib": round(float(gp["contrib"].mean()), 2),
            "contrib_gain_pct": round(100.0 * (gp["contrib"].mean() - gn["contrib"].mean()) / gn["contrib"].mean(), 1),
            "contrib_diff_bootstrap": contrib_diff,
            "n_mean_payoff": round(float(gn["net_payoff"].mean()), 2),
            "p_mean_payoff": round(float(gp["net_payoff"].mean()), 2),
            "payoff_gain_pct": round(100.0 * (gp["net_payoff"].mean() - gn["net_payoff"].mean()) / gn["net_payoff"].mean(), 1),
            "payoff_diff_bootstrap": payoff_diff,
            "matched_contrib_diff_bootstrap": matched_contrib_diff,
            "matched_payoff_diff_bootstrap": matched_payoff_diff,
            "cities_p_hurt_10r": int((cdf["payoff_gain"] < 0).sum()),
            "cities_total": int(len(cdf)),
            "total_anti_pun_tokens": round(total_anti_tokens, 1),
            "total_pro_pun_tokens": round(total_pro_tokens, 1),
            "total_anti_dwl_tokens": round(total_anti_dwl, 1),
            "total_pro_dwl_tokens": round(total_pro_dwl, 1),
            "anti_share_of_total_pun_pct": round(100.0 * total_anti_tokens / (total_anti_tokens + total_pro_tokens), 1),
        },
        "horizon_summary": horizon_summary,
        "order_sensitivity": order_check,
        "cities": city_rows,
        "correlations": correlations,
        "period_trajectories": period_traj,
        "dynamic_transitions": {
            "n_transitions": int(len(trans)),
            "cells": cells,
            "ols_delta_contrib_key": {k: ols_dc[k] for k in ("got_pun_num", "coop_num", "coop_x_pun", "period", "others_mean", "secseq")},
            "ols_next_pun_key": {k: ols_retaliate[k] for k in ("got_pun_num", "coop_num", "coop_x_pun", "period", "others_mean", "secseq")},
        },
        "archetypes": {
            "total_subjects": int(len(dyad_subj)),
            "kmeans_k4_silhouette": km["mean_silhouette"],
            "kmeans_k4_sizes": km["cluster_sizes"],
            "groups": archetype_summary,
        },
        "counterfactual": {
            "modeled_assumption": True,
            "note": "Exact accounting bound removes direct 4x deadweight tokens from antisocial punishment while holding contributions fixed. Actual behavioral response could be larger if retaliation spirals weaken.",
            "regimes": counterfactual_regimes,
        },
    }

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote verified metrics to {METRICS_PATH}")
    print(f"Contrib: {metrics['headline']['n_mean_contrib']} -> {metrics['headline']['p_mean_contrib']} (+{metrics['headline']['contrib_gain_pct']}%)")
    print(f"Net payoff: {metrics['headline']['n_mean_payoff']} -> {metrics['headline']['p_mean_payoff']} ({metrics['headline']['payoff_gain_pct']}%) | Cities hurt: {metrics['headline']['cities_p_hurt_10r']}/16")
    print(f"Antisocial DWL: {total_anti_dwl:,.0f} tokens ({metrics['headline']['anti_share_of_total_pun_pct']}% of all punishment)")
    print(f"K-Means k=4 mean silhouette: {km['mean_silhouette']}")


if __name__ == "__main__":
    main()
