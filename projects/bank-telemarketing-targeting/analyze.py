"""Bank telemarketing targeting analysis (UCI 222).

Reads pinned analysis_data/raw/bank_marketing.zip read-only, checks its SHA-256
hash against analysis_data/inventory.json, reconstructs chronological calendar
months (2008-05 to 2010-11), audits macro regime shifts and repeat-contact
Simpson's paradox, compares random 5-fold CV against a 19-month expanding
walk-forward backtest, and writes public/data/bank-telemarketing-metrics.json.
"""

from __future__ import annotations

import hashlib
import json
import math
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
INVENTORY_JSON = ROOT / "analysis_data" / "inventory.json"
ZIP_PATH = ROOT / "analysis_data" / "raw" / "bank_marketing.zip"
INNER_ZIP = "bank-additional.zip"
INNER_CSV = "bank-additional/bank-additional-full.csv"
METRICS_OUT = ROOT / "public" / "data" / "bank-telemarketing-metrics.json"

MONTH_ORDER = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
CAMP_BINS = [0, 1, 2, 3, 5, 1000]
CAMP_LABELS = ["1", "2", "3", "4-5", "6+"]

PREDIAL_NUM = ["age", "was_prev_contacted", "pdays_clean", "previous"]
PREDIAL_CAT = [
    "job", "marital", "education", "default", "housing",
    "loan", "contact", "day_of_week", "poutcome",
]
MACRO_NUM = ["emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed", "month_num"]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def two_proportion_sample_size(p1: float, p2: float) -> int:
    z_alpha = 1.959963984540054
    z_beta = 0.8416212335729143
    p_bar = 0.5 * (p1 + p2)
    num = (z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_beta * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
    return int(math.ceil(num / ((p2 - p1) ** 2)))


def fit_pred_hgb(tr: pd.DataFrame, te: pd.DataFrame, num_cols: list[str], cat_cols: list[str]) -> np.ndarray:
    x_tr = tr[num_cols + cat_cols].copy()
    x_te = te[num_cols + cat_cols].copy()
    for col in cat_cols:
        x_tr[col] = x_tr[col].astype("category")
        x_te[col] = pd.Categorical(x_te[col], categories=x_tr[col].cat.categories)
    model = HistGradientBoostingClassifier(
        max_iter=120, max_depth=5, learning_rate=0.05,
        min_samples_leaf=40, categorical_features="from_dtype", random_state=42,
    )
    model.fit(x_tr, tr["target"])
    return model.predict_proba(x_te)[:, 1]


def fit_pred_lr(tr: pd.DataFrame, te: pd.DataFrame, num_cols: list[str], cat_cols: list[str]) -> np.ndarray:
    pre = ColumnTransformer([
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
    ])
    pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, C=0.5))])
    pipe.fit(tr[num_cols + cat_cols], tr["target"])
    return pipe.predict_proba(te[num_cols + cat_cols])[:, 1]


def fit_pred_rule(tr: pd.DataFrame, te: pd.DataFrame) -> np.ndarray:
    prior = float(tr["target"].mean())
    tbl = tr.groupby(["poutcome", "age_band", "contact"])["target"].agg(["count", "sum"]).reset_index()
    tbl["p"] = (tbl["sum"] + 20.0 * prior) / (tbl["count"] + 20.0)
    merged = te.merge(tbl[["poutcome", "age_band", "contact", "p"]], on=["poutcome", "age_band", "contact"], how="left")
    return merged["p"].fillna(prior).to_numpy()


def within_month_auc(wf: pd.DataFrame, col: str) -> float:
    aucs, weights = [], []
    for _, grp in wf.groupby("ym"):
        if grp["target"].nunique() == 2:
            aucs.append(float(roc_auc_score(grp["target"], grp[col])))
            weights.append(len(grp))
    return float(np.average(aucs, weights=weights))


def monthly_queue_metrics(wf: pd.DataFrame, col: str, frac: float) -> dict:
    hits = 0
    tot_subs = int(wf["target"].sum())
    dialed = 0
    for _, grp in wf.groupby("ym"):
        y_g = grp["target"].to_numpy()
        p_g = grp[col].to_numpy()
        k = max(1, int(round(len(grp) * frac)))
        idx = np.argsort(-p_g, kind="mergesort")[:k]
        hits += int(y_g[idx].sum())
        dialed += k
    base_rate = tot_subs / len(wf)
    precision = hits / dialed
    return {
        "dialedCalls": int(dialed),
        "subscriptionsCaptured": int(hits),
        "capturePct": round(100.0 * hits / tot_subs, 2),
        "precisionPct": round(100.0 * precision, 2),
        "liftVsRandom": round(precision / base_rate, 3),
    }


def summarize_wf_model(wf: pd.DataFrame, col: str) -> dict:
    y = wf["target"].to_numpy()
    p = wf[col].to_numpy()
    actual_pct = 100.0 * float(y.mean())
    mean_pred_pct = 100.0 * float(p.mean())
    return {
        "pooledRocAuc": round(float(roc_auc_score(y, p)), 4),
        "withinMonthRocAuc": round(within_month_auc(wf, col), 4),
        "avgPrecision": round(float(average_precision_score(y, p)), 4),
        "brierScore": round(float(brier_score_loss(y, p)), 4),
        "meanPredictedPct": round(mean_pred_pct, 2),
        "calibrationGapPp": round(mean_pred_pct - actual_pct, 2),
    }


def fast_auc(y: np.ndarray, p: np.ndarray) -> float:
    """Rank-based ROC-AUC matching sklearn.metrics.roc_auc_score with ties."""
    order = np.argsort(p, kind="mergesort")
    ps = p[order]
    ys = y[order]
    n = len(ys)
    ranks = np.empty(n, dtype=float)
    i = 0
    while i < n:
        j = i + 1
        while j < n and ps[j] == ps[i]:
            j += 1
        ranks[i:j] = 0.5 * (i + j - 1) + 1.0
        i = j
    n_pos = float(ys.sum())
    n_neg = n - n_pos
    return float((ranks[ys == 1].sum() - 0.5 * n_pos * (n_pos + 1.0)) / (n_pos * n_neg))


def bootstrap_wf_diff(wf: pd.DataFrame, col_a: str, col_b: str, frac: float = 0.20, n_boot: int = 400, seed: int = 42) -> dict:
    """Month-stratified paired bootstrap for within-month AUC and Monthly Top-20% capture (A - B)."""
    rng = np.random.default_rng(seed)
    month_groups = [
        (grp["target"].to_numpy(), grp[col_a].to_numpy(), grp[col_b].to_numpy())
        for _, grp in wf.groupby("ym")
        if grp["target"].nunique() == 2
    ]
    tot_subs = float(wf["target"].sum())
    wm_diffs = np.empty(n_boot, dtype=float)
    cap_diffs = np.empty(n_boot, dtype=float)

    for b in range(n_boot):
        aucs_d, ws = [], []
        hits_a = hits_b = subs_b = 0
        for y_m, pa_m, pb_m in month_groups:
            n = len(y_m)
            idx = rng.integers(0, n, size=n)
            yb = y_m[idx]
            subs_b += int(yb.sum())
            if yb.min() != yb.max():
                aucs_d.append(fast_auc(yb, pa_m[idx]) - fast_auc(yb, pb_m[idx]))
                ws.append(n)
            k = max(1, int(round(n * frac)))
            top_a = np.argpartition(-pa_m[idx], k)[:k]
            top_b = np.argpartition(-pb_m[idx], k)[:k]
            hits_a += int(yb[top_a].sum())
            hits_b += int(yb[top_b].sum())
        wm_diffs[b] = float(np.average(aucs_d, weights=ws))
        cap_diffs[b] = 100.0 * (hits_a - hits_b) / max(1, subs_b)

    point_wm = within_month_auc(wf, col_a) - within_month_auc(wf, col_b)
    qa = monthly_queue_metrics(wf, col_a, frac)["subscriptionsCaptured"]
    qb = monthly_queue_metrics(wf, col_b, frac)["subscriptionsCaptured"]
    point_cap = 100.0 * (qa - qb) / tot_subs

    return {
        "nBoot": n_boot,
        "seed": seed,
        "withinMonthAucDiff": {
            "point": round(float(point_wm), 4),
            "ciLow": round(float(np.quantile(wm_diffs, 0.025)), 4),
            "ciHigh": round(float(np.quantile(wm_diffs, 0.975)), 4),
        },
        "top20CaptureDiffPp": {
            "point": round(float(point_cap), 2),
            "ciLow": round(float(np.quantile(cap_diffs, 0.025)), 2),
            "ciHigh": round(float(np.quantile(cap_diffs, 0.975)), 2),
        },
    }


def run_walk_forward(df: pd.DataFrame, include_diagnostics: bool = True) -> pd.DataFrame:
    months = sorted(df["ym"].unique())
    eval_months = [m for m in months if m >= "2009-01"]
    frames = []
    for m in eval_months:
        tr = df[df["ym"] < m]
        te = df[df["ym"] == m].copy()
        if te["target"].nunique() < 2:
            continue
        te["p_rule"] = fit_pred_rule(tr, te)
        te["p_hgb"] = fit_pred_hgb(tr, te, PREDIAL_NUM, PREDIAL_CAT)
        te["p_hgb_macro"] = fit_pred_hgb(tr, te, PREDIAL_NUM + MACRO_NUM, PREDIAL_CAT)
        if include_diagnostics:
            te["p_lr"] = fit_pred_lr(tr, te, PREDIAL_NUM, PREDIAL_CAT)
            te["p_hgb_camp"] = fit_pred_hgb(tr, te, PREDIAL_NUM + ["campaign"], PREDIAL_CAT)
            te["p_hgb_leak"] = fit_pred_hgb(tr, te, PREDIAL_NUM + MACRO_NUM + ["campaign", "duration"], PREDIAL_CAT)
        frames.append(te)
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    inventory = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
    expected_sha = next(item["sha256"] for item in inventory if item["name"] == "bank_marketing")
    actual_sha = sha256_file(ZIP_PATH)
    if actual_sha != expected_sha:
        raise ValueError(f"bank_marketing.zip SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")

    with zipfile.ZipFile(ZIP_PATH) as outer:
        with zipfile.ZipFile(outer.open(INNER_ZIP)) as inner:
            df = pd.read_csv(inner.open(INNER_CSV), sep=";")

    raw_rows = len(df)
    exact_dups = int(df.duplicated().sum())
    df["target"] = (df["y"] == "yes").astype(int)
    df["month_num"] = df["month"].map(MONTH_ORDER)

    mnums = df["month_num"].to_numpy()
    years = np.empty(len(df), dtype=int)
    cur_year = 2008
    for i in range(len(df)):
        if i > 0 and mnums[i] < mnums[i - 1]:
            cur_year += 1
        years[i] = cur_year
    df["year"] = years
    df["ym"] = df["year"].astype(str) + "-" + df["month_num"].astype(str).str.zfill(2)

    assert df["ym"].min() == "2008-05" and df["ym"].max() == "2010-11"
    assert df["ym"].nunique() == 26

    df["was_prev_contacted"] = (df["pdays"] != 999).astype(int)
    df["pdays_clean"] = np.where(df["pdays"] == 999, -1, df["pdays"])
    df["age_band"] = pd.cut(df["age"], bins=[0, 29, 59, 120], labels=["<30", "30-59", "60+"]).astype(str)
    df["camp_band"] = pd.cut(df["campaign"], bins=CAMP_BINS, labels=CAMP_LABELS).astype(str)

    # Yearly regime summary
    yearly_regime = []
    for yr, grp in df.groupby("year"):
        ps_rows = int((grp["poutcome"] == "success").sum())
        yearly_regime.append({
            "year": int(yr),
            "calls": int(len(grp)),
            "callSharePct": round(100.0 * len(grp) / raw_rows, 2),
            "subscriptions": int(grp["target"].sum()),
            "conversionRatePct": round(100.0 * float(grp["target"].mean()), 2),
            "avgEuribor3m": round(float(grp["euribor3m"].mean()), 3),
            "avgNrEmployed": round(float(grp["nr.employed"].mean()), 1),
            "priorSuccessRows": ps_rows,
            "priorSuccessSharePct": round(100.0 * ps_rows / len(grp), 2),
            "cellularSharePct": round(100.0 * float((grp["contact"] == "cellular").mean()), 2),
        })

    # Monthly series (26 active months)
    monthly_series = []
    for ym, grp in df.groupby("ym"):
        monthly_series.append({
            "ym": str(ym),
            "calls": int(len(grp)),
            "subscriptions": int(grp["target"].sum()),
            "conversionRatePct": round(100.0 * float(grp["target"].mean()), 2),
            "avgEuribor3m": round(float(grp["euribor3m"].mean()), 3),
            "avgNrEmployed": round(float(grp["nr.employed"].mean()), 1),
        })

    # Repeat-contact Simpson's paradox table
    campaign_simpson = {"pooled": [], "byYear": {}}
    for band in CAMP_LABELS:
        grp = df[df["camp_band"] == band]
        campaign_simpson["pooled"].append({
            "campBand": band,
            "calls": int(len(grp)),
            "subscriptions": int(grp["target"].sum()),
            "conversionRatePct": round(100.0 * float(grp["target"].mean()), 2),
        })
    for yr in (2008, 2009, 2010):
        rows = []
        for band in CAMP_LABELS:
            grp = df[(df["year"] == yr) & (df["camp_band"] == band)]
            rows.append({
                "campBand": band,
                "calls": int(len(grp)),
                "subscriptions": int(grp["target"].sum()),
                "conversionRatePct": round(100.0 * float(grp["target"].mean()), 2),
            })
        campaign_simpson["byYear"][str(yr)] = rows
    six_plus = df[df["camp_band"] == "6+"]
    campaign_simpson["shareOfSixPlusCallsIn2008Pct"] = round(100.0 * float((six_plus["year"] == 2008).mean()), 2)

    # Segment breakdown
    segment_breakdown = {}
    for col in ("poutcome", "contact", "age_band"):
        items = []
        for val, grp in df.groupby(col):
            items.append({
                "value": str(val),
                "calls": int(len(grp)),
                "subscriptions": int(grp["target"].sum()),
                "conversionRatePct": round(100.0 * float(grp["target"].mean()), 2),
            })
        segment_breakdown[col] = items

    # 1. Random 5-fold CV illusion
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    y_all = df["target"].to_numpy()
    p_rand_leak = np.zeros(raw_rows)
    p_rand_macro = np.zeros(raw_rows)
    p_rand_client = np.zeros(raw_rows)
    for tr_i, te_i in skf.split(df, y_all):
        tr, te = df.iloc[tr_i], df.iloc[te_i]
        p_rand_leak[te_i] = fit_pred_hgb(tr, te, PREDIAL_NUM + MACRO_NUM + ["campaign", "duration"], PREDIAL_CAT)
        p_rand_macro[te_i] = fit_pred_hgb(tr, te, PREDIAL_NUM + MACRO_NUM, PREDIAL_CAT)
        p_rand_client[te_i] = fit_pred_hgb(tr, te, PREDIAL_NUM, PREDIAL_CAT)

    random_cv = {
        "leakyDurationMacroHgb": {
            "rocAuc": round(float(roc_auc_score(y_all, p_rand_leak)), 4),
            "avgPrecision": round(float(average_precision_score(y_all, p_rand_leak)), 4),
        },
        "preCallMacroHgb": {
            "rocAuc": round(float(roc_auc_score(y_all, p_rand_macro)), 4),
            "avgPrecision": round(float(average_precision_score(y_all, p_rand_macro)), 4),
        },
        "clientOnlyHgb": {
            "rocAuc": round(float(roc_auc_score(y_all, p_rand_client)), 4),
            "avgPrecision": round(float(average_precision_score(y_all, p_rand_client)), 4),
        },
    }

    # 2. Strict 19-month expanding walk-forward (2009-01 to 2010-11)
    wf = run_walk_forward(df)
    model_cols = {
        "simpleRule": "p_rule",
        "preDialLogistic": "p_lr",
        "preDialHgb": "p_hgb",
        "preDialPlusCampaignHgb": "p_hgb_camp",
        "preDialPlusMacroHgb": "p_hgb_macro",
        "leakyDurationHgb": "p_hgb_leak",
    }
    wf_models = {name: summarize_wf_model(wf, col) for name, col in model_cols.items()}

    monthly_queue = {}
    for pct in (10, 20, 30):
        monthly_queue[f"top{pct}"] = {
            name: monthly_queue_metrics(wf, col, pct / 100.0)
            for name, col in model_cols.items()
        }

    # Exact-duplicate sensitivity on walk-forward
    raw_cols = [c for c in df.columns if c not in {"target", "month_num", "year", "ym", "was_prev_contacted", "pdays_clean", "age_band", "camp_band"}]
    df_dedup = df.drop_duplicates(subset=raw_cols).reset_index(drop=True)
    wf_dedup = run_walk_forward(df_dedup, include_diagnostics=False)
    dedup_sens = {
        "dedupRawRows": int(len(df_dedup)),
        "evalRows": int(len(wf_dedup)),
        "simpleRuleWithinMoAuc": round(within_month_auc(wf_dedup, "p_rule"), 4),
        "preDialHgbWithinMoAuc": round(within_month_auc(wf_dedup, "p_hgb"), 4),
        "macroHgbWithinMoAuc": round(within_month_auc(wf_dedup, "p_hgb_macro"), 4),
        "simpleRuleTop20CapturePct": monthly_queue_metrics(wf_dedup, "p_rule", 0.20)["capturePct"],
        "macroHgbTop20CapturePct": monthly_queue_metrics(wf_dedup, "p_hgb_macro", 0.20)["capturePct"],
    }

    boot_rule_vs_macro = bootstrap_wf_diff(wf, "p_rule", "p_hgb_macro", frac=0.20, n_boot=400, seed=42)
    boot_rule_vs_hgb = bootstrap_wf_diff(wf, "p_rule", "p_hgb", frac=0.20, n_boot=400, seed=42)

    base_wf_rate = float(wf["target"].mean())
    metrics = {
        "source": {
            "zipFile": "bank_marketing.zip",
            "innerCsv": INNER_CSV,
            "sha256": actual_sha,
            "rawRows": int(raw_rows),
            "exactDuplicateRows": exact_dups,
            "subscriptions": int(df["target"].sum()),
            "conversionRatePct": round(100.0 * float(df["target"].mean()), 2),
            "pdaysSentinel999Rows": int((df["pdays"] == 999).sum()),
            "zeroDurationRows": int((df["duration"] == 0).sum()),
            "zeroDurationSubs": int(df.loc[df["duration"] == 0, "target"].sum()),
            "activeMonths": int(df["ym"].nunique()),
            "periodStart": str(df["ym"].min()),
            "periodEnd": str(df["ym"].max()),
        },
        "yearlyRegime": yearly_regime,
        "monthlySeries": monthly_series,
        "campaignSimpson": campaign_simpson,
        "segmentBreakdown": segment_breakdown,
        "randomCvIllusion": random_cv,
        "walkForwardBacktest": {
            "evalMonths": int(wf["ym"].nunique()),
            "evalRows": int(len(wf)),
            "evalSubscriptions": int(wf["target"].sum()),
            "evalConversionRatePct": round(100.0 * base_wf_rate, 2),
            "models": wf_models,
            "monthlyQueueCapture": monthly_queue,
            "bootstrap": {
                "simpleRuleVsMacroHgb": boot_rule_vs_macro,
                "simpleRuleVsPreDialHgb": boot_rule_vs_hgb,
            },
            "exactDedupSensitivity": dedup_sens,
        },
        "pilotSizing": {
            "alpha": 0.05,
            "power": 0.80,
            "baselineEvalRatePct": round(100.0 * base_wf_rate, 2),
            "liftTargetPp": 3.0,
            "callsPerArmForLift3pp": two_proportion_sample_size(base_wf_rate, base_wf_rate + 0.03),
            "assumedOptOutPct": 5.0,
            "optOutGuardrailIncreasePp": 1.0,
            "callsPerArmForOptOut1pp": two_proportion_sample_size(0.05, 0.06),
        },
    }

    METRICS_OUT.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {METRICS_OUT}")
    print(f"Random CV Pre-call +macro AUC={random_cv['preCallMacroHgb']['rocAuc']:.4f} vs Walk-Forward PoolAUC={wf_models['preDialPlusMacroHgb']['pooledRocAuc']:.4f}")
    print(
        f"Walk-Forward WithinMo-AUC: Rule={wf_models['simpleRule']['withinMonthRocAuc']:.4f}, "
        f"LR={wf_models['preDialLogistic']['withinMonthRocAuc']:.4f}, "
        f"HGB={wf_models['preDialHgb']['withinMonthRocAuc']:.4f}, "
        f"MacroHGB={wf_models['preDialPlusMacroHgb']['withinMonthRocAuc']:.4f}, "
        f"Leaky={wf_models['leakyDurationHgb']['withinMonthRocAuc']:.4f}"
    )


if __name__ == "__main__":
    main()
