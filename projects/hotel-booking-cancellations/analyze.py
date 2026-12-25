"""Hotel booking cancellations & revenue exposure analysis.

Reads pinned analysis_data/portfolio-sources/hotels.csv read-only, verifies its
SHA-256 digest against sources.json, audits PMS anomalies/duplication, decomposes
revenue and late-cancel exposure, runs a leak-free 2015-2016 -> 2017 temporal
backtest on actionable No Deposit bookings, and writes
public/data/hotel-cancellations-metrics.json.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"
HOTELS_CSV = ROOT / "analysis_data" / "portfolio-sources" / "hotels.csv"
METRICS_OUT = ROOT / "public" / "data" / "hotel-cancellations-metrics.json"

MONTH_MAP = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12,
}
LEAD_BINS = [-1, 7, 30, 90, 180, 10_000]
LEAD_LABELS = ["0-7d", "8-30d", "31-90d", "91-180d", "181d+"]
SEASON_ORDER = ["Peak (Jul-Aug)", "Shoulder (Apr-Jun, Sep-Oct)", "Off-peak (Nov-Mar)"]

NUM_COLS = [
    "lead_time", "month_num", "arrival_date_week_number",
    "stays_in_weekend_nights", "stays_in_week_nights",
    "adults", "children_clean", "babies",
    "is_repeated_guest", "previous_cancellations", "previous_bookings_not_canceled",
    "adr", "nights",
]
CAT_COLS = [
    "hotel", "meal", "country_grp", "market_segment",
    "distribution_channel", "reserved_room_type", "agent_grp", "customer_type",
]
LEAK_COLS = [
    "room_changed", "booking_changes",
    "required_car_parking_spaces", "total_of_special_requests",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def two_proportion_sample_size(p1: float, p2: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Normal-approximation per-arm sample size for two-sided two-proportion test."""
    z_alpha = 1.959963984540054 if abs(alpha - 0.05) < 1e-9 else 1.959963984540054
    z_beta = 0.8416212335729143 if abs(power - 0.80) < 1e-9 else 0.8416212335729143
    p_bar = 0.5 * (p1 + p2)
    num = (z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_beta * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
    return int(math.ceil(num / ((p2 - p1) ** 2)))


def queue_metrics(df_eval: pd.DataFrame, score: np.ndarray, k: int, total_cancel_rev: float, total_late_rev: float) -> dict:
    order = np.argsort(-score, kind="mergesort")[:k]
    top = df_eval.iloc[order]
    c_rev = float(top.loc[top["is_canceled"] == 1, "booked_rev"].sum())
    l_rev = float(top.loc[top["late_cancel"] == 1, "booked_rev"].sum())
    cancel_rate = float(top["is_canceled"].mean())
    return {
        "flaggedBookings": int(k),
        "canceledRevEur": round(c_rev, 2),
        "canceledRevCapturePct": round(100.0 * c_rev / total_cancel_rev, 2),
        "actualCancelRatePct": round(100.0 * cancel_rate, 2),
        "falsePositiveRatePct": round(100.0 * (1.0 - cancel_rate), 2),
        "lateCancelRevEur": round(l_rev, 2),
        "lateCancelCapturePct": round(100.0 * l_rev / total_late_rev, 2),
    }


def model_summary(y: np.ndarray, p: np.ndarray) -> dict:
    actual_pct = 100.0 * float(y.mean())
    mean_pred_pct = 100.0 * float(p.mean())
    return {
        "rocAuc": round(float(roc_auc_score(y, p)), 4),
        "avgPrecision": round(float(average_precision_score(y, p)), 4),
        "brierScore": round(float(brier_score_loss(y, p)), 4),
        "meanPredictedPct": round(mean_pred_pct, 2),
        "calibrationGapPp": round(mean_pred_pct - actual_pct, 2),
    }


def bootstrap_differences(
    y: np.ndarray,
    rev: np.ndarray,
    p_base: np.ndarray,
    p_hgb: np.ndarray,
    top_frac: float = 0.20,
    n_boot: int = 400,
    seed: int = 42,
) -> dict:
    rng = np.random.default_rng(seed)
    n = len(y)
    k = int(round(n * top_frac))
    auc_diffs = np.empty(n_boot, dtype=float)
    cap_diffs = np.empty(n_boot, dtype=float)
    score_base = p_base * rev
    score_hgb = p_hgb * rev
    c_rev = np.where(y == 1, rev, 0.0)

    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        yb = y[idx]
        cb = c_rev[idx]
        tot_cb = cb.sum()
        auc_diffs[b] = roc_auc_score(yb, p_hgb[idx]) - roc_auc_score(yb, p_base[idx])
        top_b = np.argpartition(-score_base[idx], k)[:k]
        top_h = np.argpartition(-score_hgb[idx], k)[:k]
        cap_diffs[b] = 100.0 * (cb[top_h].sum() - cb[top_b].sum()) / tot_cb

    return {
        "nBoot": n_boot,
        "seed": seed,
        "aucDiffHgbVsPolicy": {
            "point": round(float(roc_auc_score(y, p_hgb) - roc_auc_score(y, p_base)), 4),
            "ciLow": round(float(np.quantile(auc_diffs, 0.025)), 4),
            "ciHigh": round(float(np.quantile(auc_diffs, 0.975)), 4),
        },
        "top20CaptureDiffPpHgbVsPolicy": {
            "point": round(float(
                100.0 * (
                    c_rev[np.argsort(-score_hgb, kind="mergesort")[:k]].sum()
                    - c_rev[np.argsort(-score_base, kind="mergesort")[:k]].sum()
                ) / c_rev.sum()
            ), 2),
            "ciLow": round(float(np.quantile(cap_diffs, 0.025)), 2),
            "ciHigh": round(float(np.quantile(cap_diffs, 0.975)), 2),
        },
    }


def main() -> None:
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    expected_sha = sources["hotels.csv"]["sha256"]
    actual_sha = sha256_file(HOTELS_CSV)
    if actual_sha != expected_sha:
        raise ValueError(f"hotels.csv SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")

    df = pd.read_csv(HOTELS_CSV)
    raw_rows = len(df)
    exact_dup_raw = int(df.duplicated().sum())

    df["nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df["children_clean"] = df["children"].fillna(0)
    df["guests"] = df["adults"] + df["children_clean"] + df["babies"]
    df["booked_rev"] = df["adr"] * df["nights"]
    df["month_num"] = df["arrival_date_month"].map(MONTH_MAP)
    df["arrival_date"] = pd.to_datetime(
        dict(year=df["arrival_date_year"], month=df["month_num"], day=df["arrival_date_day_of_month"])
    )
    df["booking_date"] = df["arrival_date"] - pd.to_timedelta(df["lead_time"], unit="D")
    df["res_status_date"] = pd.to_datetime(df["reservation_status_date"])
    df["days_before_arrival_status"] = (df["arrival_date"] - df["res_status_date"]).dt.days
    df["late_cancel"] = ((df["is_canceled"] == 1) & (df["days_before_arrival_status"] <= 14)).astype(int)
    df["room_changed"] = (df["reserved_room_type"] != df["assigned_room_type"]).astype(int)
    df["season"] = np.where(
        df["month_num"].isin([7, 8]), "Peak (Jul-Aug)",
        np.where(df["month_num"].isin([4, 5, 6, 9, 10]), "Shoulder (Apr-Jun, Sep-Oct)", "Off-peak (Nov-Mar)"),
    )
    df["lead_band"] = pd.cut(df["lead_time"], bins=LEAD_BINS, labels=LEAD_LABELS).astype(str)

    valid_mask = (df["adr"] > 0) & (df["adr"] <= 1000) & (df["nights"] > 0) & (df["guests"] > 0)
    valid = df.loc[valid_mask].copy()
    valid_dedup = valid.drop_duplicates().copy()

    # Non Refund audit on raw dataset (before commercial filter) to preserve exact PMS artifact count
    nr_raw = df[df["deposit_type"] == "Non Refund"]
    nd_raw_canceled = df[(df["deposit_type"] == "No Deposit") & (df["is_canceled"] == 1)]
    hotel_deposit_rows = []
    for (hotel, deposit), grp in valid.groupby(["hotel", "deposit_type"]):
        c_rev = float(grp.loc[grp["is_canceled"] == 1, "booked_rev"].sum())
        l_rev = float(grp.loc[grp["late_cancel"] == 1, "booked_rev"].sum())
        hotel_deposit_rows.append({
            "hotel": str(hotel),
            "depositType": str(deposit),
            "bookings": int(len(grp)),
            "cancelRatePct": round(100.0 * float(grp["is_canceled"].mean()), 2),
            "bookedRevEur": round(float(grp["booked_rev"].sum()), 2),
            "canceledRevEur": round(c_rev, 2),
            "lateCancelRevEur": round(l_rev, 2),
        })

    # Headline totals on valid commercial bookings
    tot_booked_rev = float(valid["booked_rev"].sum())
    tot_canceled_rev = float(valid.loc[valid["is_canceled"] == 1, "booked_rev"].sum())
    tot_late_rev = float(valid.loc[valid["late_cancel"] == 1, "booked_rev"].sum())

    nd_valid = valid[valid["deposit_type"] == "No Deposit"].copy()
    nd_canceled_rev = float(nd_valid.loc[nd_valid["is_canceled"] == 1, "booked_rev"].sum())
    nd_late_rev = float(nd_valid.loc[nd_valid["late_cancel"] == 1, "booked_rev"].sum())

    # Segment exposure (valid vs exact-deduped)
    dedup_tot_canceled_rev = float(valid_dedup.loc[valid_dedup["is_canceled"] == 1, "booked_rev"].sum())
    segment_exposure = []
    for seg, grp in valid.groupby("market_segment"):
        c_rev = float(grp.loc[grp["is_canceled"] == 1, "booked_rev"].sum())
        nd_c_rev = float(grp.loc[(grp["deposit_type"] == "No Deposit") & (grp["is_canceled"] == 1), "booked_rev"].sum())
        nr_c_rev = float(grp.loc[(grp["deposit_type"] == "Non Refund") & (grp["is_canceled"] == 1), "booked_rev"].sum())
        l_rev = float(grp.loc[grp["late_cancel"] == 1, "booked_rev"].sum())
        nd_l_rev = float(grp.loc[(grp["deposit_type"] == "No Deposit") & (grp["late_cancel"] == 1), "booked_rev"].sum())
        dgrp = valid_dedup[valid_dedup["market_segment"] == seg]
        d_c_rev = float(dgrp.loc[dgrp["is_canceled"] == 1, "booked_rev"].sum())
        segment_exposure.append({
            "segment": str(seg),
            "bookings": int(len(grp)),
            "nights": int(grp["nights"].sum()),
            "meanAdrEur": round(float(grp["adr"].mean()), 2),
            "medianAdrEur": round(float(grp["adr"].median()), 2),
            "p25AdrEur": round(float(grp["adr"].quantile(0.25)), 2),
            "p75AdrEur": round(float(grp["adr"].quantile(0.75)), 2),
            "meanLeadDays": round(float(grp["lead_time"].mean()), 1),
            "cancelRatePct": round(100.0 * float(grp["is_canceled"].mean()), 2),
            "bookedRevEur": round(float(grp["booked_rev"].sum()), 2),
            "canceledRevEur": round(c_rev, 2),
            "canceledRevSharePct": round(100.0 * c_rev / tot_canceled_rev, 2),
            "noDepositCanceledRevEur": round(nd_c_rev, 2),
            "noDepositCanceledRevSharePct": round(100.0 * nd_c_rev / nd_canceled_rev, 2),
            "nonRefundCanceledRevEur": round(nr_c_rev, 2),
            "lateCancelRevEur": round(l_rev, 2),
            "noDepositLateCancelRevEur": round(nd_l_rev, 2),
            "noDepositLateCancelRevSharePct": round(100.0 * nd_l_rev / nd_late_rev, 2),
            "exactDedupBookings": int(len(dgrp)),
            "exactDedupCancelRatePct": round(100.0 * float(dgrp["is_canceled"].mean()), 2) if len(dgrp) else 0.0,
            "exactDedupCanceledRevEur": round(d_c_rev, 2),
            "exactDedupCanceledRevSharePct": round(100.0 * d_c_rev / dedup_tot_canceled_rev, 2) if len(dgrp) else 0.0,
        })
    segment_exposure.sort(key=lambda r: r["canceledRevEur"], reverse=True)

    # Lead-time bands (No Deposit valid commercial)
    lead_time_bands = []
    for band in LEAD_LABELS:
        grp = nd_valid[nd_valid["lead_band"] == band]
        c_grp = grp[grp["is_canceled"] == 1]
        c_rev = float(c_grp["booked_rev"].sum())
        l_rev = float(grp.loc[grp["late_cancel"] == 1, "booked_rev"].sum())
        lead_time_bands.append({
            "leadBand": band,
            "bookings": int(len(grp)),
            "nights": int(grp["nights"].sum()),
            "meanAdrEur": round(float(grp["adr"].mean()), 2),
            "cancelRatePct": round(100.0 * float(grp["is_canceled"].mean()), 2),
            "bookedRevEur": round(float(grp["booked_rev"].sum()), 2),
            "canceledRevEur": round(c_rev, 2),
            "cancelRevPct": round(100.0 * c_rev / float(grp["booked_rev"].sum()), 2),
            "lateCancelRevEur": round(l_rev, 2),
            "lateShareOfCancelsPct": round(100.0 * float(grp["late_cancel"].sum()) / max(1, len(c_grp)), 2),
        })

    # Hotel x Season (No Deposit valid commercial)
    hotel_seasonality = []
    for hotel in ("City Hotel", "Resort Hotel"):
        for season in SEASON_ORDER:
            grp = nd_valid[(nd_valid["hotel"] == hotel) & (nd_valid["season"] == season)]
            c_rev = float(grp.loc[grp["is_canceled"] == 1, "booked_rev"].sum())
            l_rev = float(grp.loc[grp["late_cancel"] == 1, "booked_rev"].sum())
            hotel_seasonality.append({
                "hotel": hotel,
                "season": season,
                "bookings": int(len(grp)),
                "nights": int(grp["nights"].sum()),
                "meanAdrEur": round(float(grp["adr"].mean()), 2),
                "medianAdrEur": round(float(grp["adr"].median()), 2),
                "p25AdrEur": round(float(grp["adr"].quantile(0.25)), 2),
                "p75AdrEur": round(float(grp["adr"].quantile(0.75)), 2),
                "cancelRatePct": round(100.0 * float(grp["is_canceled"].mean()), 2),
                "bookedRevEur": round(float(grp["booked_rev"].sum()), 2),
                "canceledRevEur": round(c_rev, 2),
                "cancelRevPct": round(100.0 * c_rev / float(grp["booked_rev"].sum()), 2),
                "lateCancelRevEur": round(l_rev, 2),
            })

    # Post-booking leakage audit (valid commercial)
    leakage_audit = {
        "roomChanged": {
            "rows": int((valid["room_changed"] == 1).sum()),
            "cancelRatePct": round(100.0 * float(valid.loc[valid["room_changed"] == 1, "is_canceled"].mean()), 2),
            "unchangedRows": int((valid["room_changed"] == 0).sum()),
            "unchangedCancelRatePct": round(100.0 * float(valid.loc[valid["room_changed"] == 0, "is_canceled"].mean()), 2),
        },
        "bookingChangesPositive": {
            "rows": int((valid["booking_changes"] > 0).sum()),
            "cancelRatePct": round(100.0 * float(valid.loc[valid["booking_changes"] > 0, "is_canceled"].mean()), 2),
            "zeroRows": int((valid["booking_changes"] == 0).sum()),
            "zeroCancelRatePct": round(100.0 * float(valid.loc[valid["booking_changes"] == 0, "is_canceled"].mean()), 2),
        },
    }

    # Leak-free temporal backtest: train on resolved 2015-2016 No Deposit, test on 2017 No Deposit arrivals
    train = nd_valid[(nd_valid["arrival_date"] < "2017-01-01") & (nd_valid["res_status_date"] < "2017-01-01")].copy()
    test = nd_valid[nd_valid["arrival_date"] >= "2017-01-01"].copy()
    excluded_unresolved_2015_16 = int(
        len(nd_valid[(nd_valid["arrival_date"] < "2017-01-01") & (nd_valid["res_status_date"] >= "2017-01-01")])
    )

    train["country_clean"] = train["country"].fillna("UNK")
    test["country_clean"] = test["country"].fillna("UNK")
    top_countries = train["country_clean"].value_counts().head(15).index
    train["country_grp"] = np.where(train["country_clean"].isin(top_countries), train["country_clean"], "OTHER")
    test["country_grp"] = np.where(test["country_clean"].isin(top_countries), test["country_clean"], "OTHER")

    train["agent_str"] = train["agent"].fillna(-1).astype(int).astype(str)
    test["agent_str"] = test["agent"].fillna(-1).astype(int).astype(str)
    top_agents = train["agent_str"].value_counts().head(15).index
    train["agent_grp"] = np.where(train["agent_str"].isin(top_agents), train["agent_str"], "OTHER")
    test["agent_grp"] = np.where(test["agent_str"].isin(top_agents), test["agent_str"], "OTHER")

    # 1. Policy baseline (m-estimate smoothed hotel x market_segment x lead_band)
    prior = float(train["is_canceled"].mean())
    grp_tbl = train.groupby(["hotel", "market_segment", "lead_band"])["is_canceled"].agg(["count", "sum"]).reset_index()
    grp_tbl["p_base"] = (grp_tbl["sum"] + 20.0 * prior) / (grp_tbl["count"] + 20.0)
    test = test.merge(grp_tbl[["hotel", "market_segment", "lead_band", "p_base"]], on=["hotel", "market_segment", "lead_band"], how="left")
    test["p_base"] = test["p_base"].fillna(prior)

    # 2. Booking-time Logistic Regression (with scaling to converge cleanly)
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUM_COLS),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CAT_COLS),
    ])
    lr_pipe = Pipeline([
        ("pre", pre),
        ("clf", LogisticRegression(max_iter=1000, C=0.5)),
    ])
    lr_pipe.fit(train[NUM_COLS + CAT_COLS], train["is_canceled"])
    test["p_lr"] = lr_pipe.predict_proba(test[NUM_COLS + CAT_COLS])[:, 1]

    # 3. Booking-time HistGradientBoostingClassifier
    X_tr = train[NUM_COLS + CAT_COLS].copy()
    X_te = test[NUM_COLS + CAT_COLS].copy()
    for col in CAT_COLS:
        X_tr[col] = X_tr[col].astype("category")
        X_te[col] = pd.Categorical(X_te[col], categories=X_tr[col].cat.categories)
    hgb = HistGradientBoostingClassifier(
        max_iter=200, max_depth=6, learning_rate=0.05,
        min_samples_leaf=50, categorical_features="from_dtype", random_state=42,
    )
    hgb.fit(X_tr, train["is_canceled"])
    test["p_hgb"] = hgb.predict_proba(X_te)[:, 1]

    # 4. Leaky HGB diagnostic (adds post-booking fields to demonstrate illusory inflation)
    X_tr_l = train[NUM_COLS + LEAK_COLS + CAT_COLS].copy()
    X_te_l = test[NUM_COLS + LEAK_COLS + CAT_COLS].copy()
    for col in CAT_COLS:
        X_tr_l[col] = X_tr_l[col].astype("category")
        X_te_l[col] = pd.Categorical(X_te_l[col], categories=X_tr_l[col].cat.categories)
    hgb_leak = HistGradientBoostingClassifier(
        max_iter=200, max_depth=6, learning_rate=0.05,
        min_samples_leaf=50, categorical_features="from_dtype", random_state=42,
    )
    hgb_leak.fit(X_tr_l, train["is_canceled"])
    test["p_leak"] = hgb_leak.predict_proba(X_te_l)[:, 1]

    y_test = test["is_canceled"].to_numpy()
    rev_test = test["booked_rev"].to_numpy()
    total_test_booked_rev = float(rev_test.sum())
    total_test_cancel_rev = float(test.loc[test["is_canceled"] == 1, "booked_rev"].sum())
    total_test_late_rev = float(test.loc[test["late_cancel"] == 1, "booked_rev"].sum())

    queue_capture = {}
    for pct in (10, 20, 30):
        k = int(round(len(test) * pct / 100.0))
        queue_capture[f"top{pct}"] = {
            "bookedValueOnly": queue_metrics(test, rev_test, k, total_test_cancel_rev, total_test_late_rev),
            "policyBaselineExpectedLoss": queue_metrics(test, test["p_base"].to_numpy() * rev_test, k, total_test_cancel_rev, total_test_late_rev),
            "bookingTimeHgbExpectedLoss": queue_metrics(test, test["p_hgb"].to_numpy() * rev_test, k, total_test_cancel_rev, total_test_late_rev),
        }

    # Sensitivity checks on 2017 test set
    def sensitivity_slice(mask: pd.Series, name: str) -> dict:
        sub = test.loc[mask].reset_index(drop=True)
        ys = sub["is_canceled"].to_numpy()
        rs = sub["booked_rev"].to_numpy()
        tot_cs = float(sub.loc[sub["is_canceled"] == 1, "booked_rev"].sum())
        tot_ls = float(sub.loc[sub["late_cancel"] == 1, "booked_rev"].sum())
        k20 = int(round(len(sub) * 0.20))
        return {
            "label": name,
            "rows": int(len(sub)),
            "cancelRatePct": round(100.0 * float(ys.mean()), 2),
            "policyAuc": round(float(roc_auc_score(ys, sub["p_base"].to_numpy())), 4),
            "hgbAuc": round(float(roc_auc_score(ys, sub["p_hgb"].to_numpy())), 4),
            "policyTop20CapturePct": queue_metrics(sub, sub["p_base"].to_numpy() * rs, k20, tot_cs, tot_ls)["canceledRevCapturePct"],
            "hgbTop20CapturePct": queue_metrics(sub, sub["p_hgb"].to_numpy() * rs, k20, tot_cs, tot_ls)["canceledRevCapturePct"],
        }

    dedup_key_cols = [c for c in df.columns if c in pd.read_csv(HOTELS_CSV, nrows=0).columns]
    test_is_unique = ~test[dedup_key_cols].duplicated()

    boot = bootstrap_differences(
        y_test, rev_test,
        test["p_base"].to_numpy(), test["p_hgb"].to_numpy(),
        top_frac=0.20, n_boot=400, seed=42,
    )

    # Pilot sizing (two-sided alpha=0.05, 80% power)
    top20_hgb_cancel_rate = queue_capture["top20"]["bookingTimeHgbExpectedLoss"]["actualCancelRatePct"] / 100.0
    n_cancel_5pp = two_proportion_sample_size(top20_hgb_cancel_rate, top20_hgb_cancel_rate - 0.05)
    n_conv_guardrail_2pp = two_proportion_sample_size(0.70, 0.68)

    metrics = {
        "source": {
            "file": "hotels.csv",
            "sha256": actual_sha,
            "rawRows": int(raw_rows),
            "arrivalStart": str(df["arrival_date"].min().date()),
            "arrivalEnd": str(df["arrival_date"].max().date()),
            "validCommercialRows": int(len(valid)),
            "excludedRows": int(raw_rows - len(valid)),
            "exclusionBreakdown": {
                "adrLeZero": int((df["adr"] <= 0).sum()),
                "adrGt1000": int((df["adr"] > 1000).sum()),
                "zeroNights": int((df["nights"] == 0).sum()),
                "zeroGuests": int((df["guests"] == 0).sum()),
            },
            "exactDuplicateRawRows": exact_dup_raw,
        },
        "headline": {
            "validBookings": int(len(valid)),
            "validNights": int(valid["nights"].sum()),
            "totalBookedRevEur": round(tot_booked_rev, 2),
            "canceledBookedRevEur": round(tot_canceled_rev, 2),
            "canceledRevSharePct": round(100.0 * tot_canceled_rev / tot_booked_rev, 2),
            "bookingCancelRatePct": round(100.0 * float(valid["is_canceled"].mean()), 2),
            "lateCancelRevEur": round(tot_late_rev, 2),
            "lateCancelShareOfCanceledRevPct": round(100.0 * tot_late_rev / tot_canceled_rev, 2),
            "noDepositBookings": int(len(nd_valid)),
            "noDepositBookedRevEur": round(float(nd_valid["booked_rev"].sum()), 2),
            "noDepositCanceledRevEur": round(nd_canceled_rev, 2),
            "noDepositCancelRatePct": round(100.0 * float(nd_valid["is_canceled"].mean()), 2),
            "noDepositLateCancelRevEur": round(nd_late_rev, 2),
        },
        "nonRefundAudit": {
            "rawRows": int(len(nr_raw)),
            "rawCanceled": int(nr_raw["is_canceled"].sum()),
            "rawCancelRatePct": round(100.0 * float(nr_raw["is_canceled"].mean()), 2),
            "exactDuplicateRows": int(nr_raw.duplicated().sum()),
            "exactDuplicatePct": round(100.0 * float(nr_raw.duplicated().mean()), 2),
            "prtCountryRows": int((nr_raw["country"] == "PRT").sum()),
            "prtCountryPct": round(100.0 * float((nr_raw["country"] == "PRT").mean()), 2),
            "groupsAndOfflineTaRows": int(nr_raw["market_segment"].isin(["Groups", "Offline TA/TO"]).sum()),
            "groupsAndOfflineTaPct": round(100.0 * float(nr_raw["market_segment"].isin(["Groups", "Offline TA/TO"]).mean()), 2),
            "medianDaysBeforeArrivalCanceled": float(nr_raw.loc[nr_raw["is_canceled"] == 1, "days_before_arrival_status"].median()),
            "noDepositMedianDaysBeforeArrivalCanceled": float(nd_raw_canceled["days_before_arrival_status"].median()),
            "hotelDepositBreakdown": hotel_deposit_rows,
        },
        "segmentExposure": segment_exposure,
        "leadTimeBands": lead_time_bands,
        "hotelSeasonality": hotel_seasonality,
        "leakageAudit": leakage_audit,
        "temporalBacktest": {
            "splitRule": "Train: No Deposit valid bookings with arrival_date < 2017-01-01 and reservation_status_date < 2017-01-01. Test: 2017 No Deposit arrivals.",
            "excludedUnresolvedPre2017": excluded_unresolved_2015_16,
            "trainRows": int(len(train)),
            "trainCancelRatePct": round(100.0 * prior, 2),
            "testRows": int(len(test)),
            "testCancelRatePct": round(100.0 * float(y_test.mean()), 2),
            "testBookedRevEur": round(total_test_booked_rev, 2),
            "testCanceledRevEur": round(total_test_cancel_rev, 2),
            "testLateCancelRevEur": round(total_test_late_rev, 2),
            "models": {
                "policyBaseline": model_summary(y_test, test["p_base"].to_numpy()),
                "bookingTimeLogistic": model_summary(y_test, test["p_lr"].to_numpy()),
                "bookingTimeHgb": model_summary(y_test, test["p_hgb"].to_numpy()),
                "leakyHgbDiagnostic": model_summary(y_test, test["p_leak"].to_numpy()),
            },
            "bootstrap": boot,
            "queueCapture": queue_capture,
            "sensitivities": {
                "bookedIn2017Only": sensitivity_slice(test["booking_date"] >= "2017-01-01", "Booked & arriving in 2017"),
                "exactDedupTest": sensitivity_slice(test_is_unique, "Exact-deduplicated 2017 arrivals"),
            },
        },
        "pilotSizing": {
            "alpha": 0.05,
            "power": 0.80,
            "cancelReductionTargetPp": 5.0,
            "baselineTop20CancelRatePct": round(100.0 * top20_hgb_cancel_rate, 2),
            "sessionsPerArmForCancel5pp": n_cancel_5pp,
            "checkoutConversionGuardrailDropPp": 2.0,
            "assumedCheckoutConversionPct": 70.0,
            "sessionsPerArmForGuardrail2pp": n_conv_guardrail_2pp,
        },
    }

    METRICS_OUT.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {METRICS_OUT}")
    print(
        f"Valid: {len(valid):,} | Booked: EUR {tot_booked_rev/1e6:.2f}M | Canceled: EUR {tot_canceled_rev/1e6:.2f}M "
        f"({100*tot_canceled_rev/tot_booked_rev:.2f}%)"
    )
    print(
        f"Backtest 2017 (n={len(test):,}, cancel={100*y_test.mean():.2f}%): "
        f"Policy AUC={metrics['temporalBacktest']['models']['policyBaseline']['rocAuc']:.4f}, "
        f"LR AUC={metrics['temporalBacktest']['models']['bookingTimeLogistic']['rocAuc']:.4f}, "
        f"HGB AUC={metrics['temporalBacktest']['models']['bookingTimeHgb']['rocAuc']:.4f}, "
        f"Leaky AUC={metrics['temporalBacktest']['models']['leakyHgbDiagnostic']['rocAuc']:.4f}"
    )


if __name__ == "__main__":
    main()
