"""Generate 3 evidence graphics and schema-v2 manifest for hotel-booking-cancellations."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import chart_theme as ct  # noqa: E402

METRICS_PATH = ROOT / "public" / "data" / "hotel-cancellations-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "hotel-booking-cancellations.json"
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"

IMG_EXPOSURE = ROOT / "public" / "images" / "hotel-cancellations-exposure.png"
IMG_SEASON = ROOT / "public" / "images" / "hotel-cancellations-seasonality-leadtime.png"
IMG_BACKTEST = ROOT / "public" / "images" / "hotel-cancellations-backtest.png"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_exposure(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.15, 0.95]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.085, right=0.965, top=0.80, bottom=0.15, wspace=0.34)

    segs = metrics["segmentExposure"][:5][::-1]
    labels = [s["segment"] for s in segs]
    y = np.arange(len(segs))

    nd_m = np.array([s["noDepositCanceledRevEur"] / 1e6 for s in segs])
    other_m = np.array([(s["canceledRevEur"] - s["noDepositCanceledRevEur"]) / 1e6 for s in segs])

    ct.style_axis(ax1, "x")
    ax1.barh(y, nd_m, height=0.56, color=ct.ACCENT, label="No Deposit (actionable)")
    ax1.barh(y, other_m, left=nd_m, height=0.56, color=ct.HIGHLIGHT, label="Non Refund / Refundable")
    for yi, s, tot in zip(y, segs, nd_m + other_m):
        ax1.text(tot + 0.16, yi, f"€{tot:.2f}M ({s['canceledRevSharePct']:.1f}%)",
                 va="center", ha="left", fontsize=8.5, fontweight="bold", color=ct.INK)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.2)
    ax1.set_xlim(0, 13.4)
    ax1.set_xlabel("Canceled booked revenue (€ millions)")
    ax1.set_title("Canceled revenue by segment & deposit type", loc="left", fontsize=11.3, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="lower right", fontsize=8.3)

    raw_rates = [s["cancelRatePct"] for s in segs]
    dedup_rates = [s["exactDedupCancelRatePct"] for s in segs]
    h = 0.34
    ct.style_axis(ax2, "x")
    ax2.barh(y + h / 2, raw_rates, height=h, color=ct.HIGHLIGHT, alpha=0.88, label="All valid rows (n = 117,398)")
    ax2.barh(y - h / 2, dedup_rates, height=h, color=ct.SECONDARY, label="Exact-deduplicated (n = 85,585)")
    for yi, rr, dr in zip(y, raw_rates, dedup_rates):
        ax2.text(rr + 1.0, yi + h / 2, f"{rr:.1f}%", va="center", ha="left", fontsize=8.0, fontweight="bold", color=ct.HIGHLIGHT)
        ax2.text(dr + 1.0, yi - h / 2, f"{dr:.1f}%", va="center", ha="left", fontsize=8.0, fontweight="bold", color=ct.SECONDARY)
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=9.2)
    ax2.set_xlim(0, 74)
    ax2.set_xlabel("Booking cancellation rate (%)")
    ax2.set_title("Duplicate-block collapse vs stable Online TA", loc="left", fontsize=11.3, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="lower right", fontsize=8.1)

    ct.add_header(
        fig,
        "Online TA drives €10.2M of canceled bookings; Non Refund hides block artifacts",
        "Valid commercial bookings (n = 117,398, €42.71M booked); Non Refund is 92.9% exact-duplicate PRT allotments",
    )
    ct.add_source(fig, "António, de Almeida & Nunes (2019), Data in Brief / TidyTuesday hotels.csv (CC BY 4.0).")
    fig.savefig(IMG_EXPOSURE, dpi=ct.DPI)
    plt.close(fig)


def plot_seasonality_and_leadtime(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.0, 1.15]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.068, right=0.965, top=0.80, bottom=0.17, wspace=0.30)

    bands = metrics["leadTimeBands"]
    x1 = np.arange(len(bands))
    c_rev = np.array([b["canceledRevEur"] / 1e6 for b in bands])
    l_rev = np.array([b["lateCancelRevEur"] / 1e6 for b in bands])
    early_rev = c_rev - l_rev

    ct.style_axis(ax1, "y")
    ax1.bar(x1, l_rev, width=0.56, color=ct.HIGHLIGHT, label="Late cancel (≤14d before arrival)")
    ax1.bar(x1, early_rev, bottom=l_rev, width=0.56, color=ct.ACCENT, label="Earlier cancel (>14d)")
    for xi, b, tot in zip(x1, bands, c_rev):
        ax1.text(xi, tot + 0.10, f"€{tot:.2f}M\n({b['cancelRatePct']:.1f}%)",
                 ha="center", va="bottom", fontsize=8.1, fontweight="bold", color=ct.INK)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([b["leadBand"] for b in bands], fontsize=8.9)
    ax1.set_ylim(0, 4.95)
    ax1.set_xlabel("Booking lead time")
    ax1.set_ylabel("Canceled booked revenue (€ millions)")
    ax1.set_title("No Deposit exposure by lead-time band", loc="left", fontsize=11.3, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", fontsize=8.1)

    hs = metrics["hotelSeasonality"]
    season_short = {
        "Peak (Jul-Aug)": "Peak\n(Jul–Aug)",
        "Shoulder (Apr-Jun, Sep-Oct)": "Shoulder\n(Apr–Jun, Sep–Oct)",
        "Off-peak (Nov-Mar)": "Off-peak\n(Nov–Mar)",
    }
    seasons = ["Peak (Jul-Aug)", "Shoulder (Apr-Jun, Sep-Oct)", "Off-peak (Nov-Mar)"]
    x2 = np.arange(len(seasons))
    w = 0.36
    city = [next(r for r in hs if r["hotel"] == "City Hotel" and r["season"] == s) for s in seasons]
    resort = [next(r for r in hs if r["hotel"] == "Resort Hotel" and r["season"] == s) for s in seasons]

    ct.style_axis(ax2, "y")
    city_vals = [r["canceledRevEur"] / 1e6 for r in city]
    resort_vals = [r["canceledRevEur"] / 1e6 for r in resort]
    ax2.bar(x2 - w / 2, city_vals, width=w, color=ct.ACCENT, label="City Hotel")
    ax2.bar(x2 + w / 2, resort_vals, width=w, color=ct.SECONDARY, label="Resort Hotel")
    for xi, r, v in zip(x2 - w / 2, city, city_vals):
        ax2.text(xi, v + 0.08, f"€{v:.2f}M\nADR €{r['meanAdrEur']:.0f}",
                 ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=ct.ACCENT)
    for xi, r, v in zip(x2 + w / 2, resort, resort_vals):
        ax2.text(xi, v + 0.08, f"€{v:.2f}M\nADR €{r['meanAdrEur']:.0f}",
                 ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=ct.SECONDARY)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([season_short[s] for s in seasons], fontsize=8.8)
    ax2.set_ylim(0, 4.35)
    ax2.set_ylabel("Canceled booked revenue (€ millions)")
    ax2.set_title("No Deposit canceled revenue by hotel & season", loc="left", fontsize=11.3, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper right", fontsize=8.3)

    ct.add_header(
        fig,
        "Mid-lead bookings and peak/shoulder seasons carry the heaviest flexible risk",
        "Actionable No Deposit bookings only (n = 102,650; €13.10M canceled, €3.15M late-canceled ≤14 days before arrival)",
    )
    ct.add_source(fig, "António, de Almeida & Nunes (2019), hotels.csv (CC BY 4.0). Late cancel uses days between arrival and reservation_status_date.")
    fig.savefig(IMG_SEASON, dpi=ct.DPI)
    plt.close(fig)


def plot_backtest(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.02, 1.08]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.068, right=0.965, top=0.80, bottom=0.17, wspace=0.30)

    m = metrics["temporalBacktest"]["models"]
    model_items = [
        ("Policy baseline\n(hotel×seg×lead)", m["policyBaseline"], ct.BORDER),
        ("Booking-time\nLogistic", m["bookingTimeLogistic"], ct.SECONDARY),
        ("Booking-time\nHGB", m["bookingTimeHgb"], ct.ACCENT),
        ("Leaky HGB\n(+post-booking)*", m["leakyHgbDiagnostic"], ct.WARNING),
    ]
    x1 = np.arange(len(model_items))
    w = 0.36
    aucs = [item[1]["rocAuc"] for item in model_items]
    aps = [item[1]["avgPrecision"] for item in model_items]
    cols = [item[2] for item in model_items]

    ct.style_axis(ax1, "y")
    ax1.bar(x1 - w / 2, aucs, width=w, color=cols, edgecolor=ct.INK, linewidth=0.5, label="ROC-AUC")
    ax1.bar(x1 + w / 2, aps, width=w, color=cols, alpha=0.55, edgecolor=ct.INK, linewidth=0.5, hatch="//", label="Avg Precision")
    for xi, a, ap in zip(x1, aucs, aps):
        ax1.text(xi - w / 2, a + 0.015, f"{a:.3f}", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=ct.INK)
        ax1.text(xi + w / 2, ap + 0.015, f"{ap:.3f}", ha="center", va="bottom", fontsize=7.8, color=ct.MUTED)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([item[0] for item in model_items], fontsize=8.3)
    ax1.set_ylim(0.30, 0.96)
    ax1.set_ylabel("Out-of-time score (2017 arrivals)")
    ax1.set_title("Strict booking-time vs leaky HGB (*diagnostic only)", loc="left", fontsize=10.8, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", fontsize=8.1)

    qc = metrics["temporalBacktest"]["queueCapture"]
    tiers = ["top10", "top20", "top30"]
    tier_labels = ["Top 10%\n(3,607)", "Top 20%\n(7,214)", "Top 30%\n(10,820)"]
    x2 = np.arange(len(tiers))
    wt = 0.25

    ct.style_axis(ax2, "y")
    series = [
        ("Booked value only", "bookedValueOnly", ct.BORDER, -wt),
        ("Policy baseline × value", "policyBaselineExpectedLoss", ct.SECONDARY, 0.0),
        ("Booking-time HGB × value", "bookingTimeHgbExpectedLoss", ct.ACCENT, wt),
    ]
    for label, key, col, offset in series:
        vals = [qc[t][key]["canceledRevCapturePct"] for t in tiers]
        prec = [qc[t][key]["actualCancelRatePct"] for t in tiers]
        ax2.bar(x2 + offset, vals, width=wt, color=col, edgecolor=ct.INK, linewidth=0.4, label=label)
        for xi, v, p in zip(x2 + offset, vals, prec):
            ax2.text(xi, v + 1.2, f"{v:.1f}%\n({p:.0f}%)", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=ct.INK)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(tier_labels, fontsize=8.6)
    ax2.set_ylim(0, 89)
    ax2.set_xlabel("2017 review / prompt queue size (bookings)")
    ax2.set_ylabel("Share of 2017 canceled revenue captured (%)")
    ax2.set_title("Queue capture & (cancel precision) on 2017 No Deposit", loc="left", fontsize=10.8, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper left", fontsize=8.0)

    ct.add_header(
        fig,
        "Booking-time HGB beats the policy table (+0.120 AUC) without post-booking leakage",
        f"Train: resolved 2015–2016 No Deposit (n = {metrics['temporalBacktest']['trainRows']:,}) → Test: 2017 No Deposit arrivals (n = {metrics['temporalBacktest']['testRows']:,}; €{metrics['temporalBacktest']['testCanceledRevEur']/1e6:.2f}M canceled)",
    )
    ct.add_source(fig, "António, de Almeida & Nunes (2019), hotels.csv (CC BY 4.0). *Leaky HGB adds assigned room, changes, parking & special requests.")
    fig.savefig(IMG_BACKTEST, dpi=ct.DPI)
    plt.close(fig)


def main() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))

    plot_exposure(metrics)
    plot_seasonality_and_leadtime(metrics)
    plot_backtest(metrics)

    artifacts = [
        "/images/hotel-cancellations-exposure.png",
        "/images/hotel-cancellations-seasonality-leadtime.png",
        "/images/hotel-cancellations-backtest.png",
    ]
    artifact_hashes = {
        "/images/hotel-cancellations-exposure.png": sha256_file(IMG_EXPOSURE),
        "/images/hotel-cancellations-seasonality-leadtime.png": sha256_file(IMG_SEASON),
        "/images/hotel-cancellations-backtest.png": sha256_file(IMG_BACKTEST),
    }

    manifest = {
        "schemaVersion": 2,
        "caseId": "hotel-booking-cancellations",
        "status": "verified",
        "source": {
            "publisher": "Data in Brief (António, de Almeida & Nunes, 2019) via TidyTuesday",
            "name": "Hotel booking demand datasets (City Hotel & Resort Hotel, Portugal)",
            "url": "https://github.com/rfordatascience/tidytuesday/blob/main/data/2020/2020-02-11/readme.md",
            "paperUrl": "https://doi.org/10.1016/j.dib.2018.11.126",
            "license": "CC BY 4.0",
            "sha256": sources["hotels.csv"]["sha256"],
            "rows": metrics["source"]["rawRows"],
            "validCommercialRows": metrics["source"]["validCommercialRows"],
            "grain": "One row per hotel booking record across City Hotel and Resort Hotel (no unique reservation key).",
            "analysisPeriod": [metrics["source"]["arrivalStart"], metrics["source"]["arrivalEnd"]],
        },
        "validation": {
            "checks": [
                "Verified SHA-256 digest of hotels.csv against analysis_data/portfolio-sources/sources.json",
                "Audited and excluded 1,992 non-commercial/anomalous rows (adr<=0, adr>1000, nights=0, guests=0)",
                "Identified 14,587 Non Refund rows (99.4% canceled, 92.9% exact-duplicate PRT Groups/Offline TA/TO blocks)",
                "Independently verified headline, Non Refund audit, segments, lead bands, split, and leakage counts in DuckDB SQL",
                "Trained on resolved 2015-2016 No Deposit bookings only and evaluated out-of-time on 2017 arrivals with bootstrap 95% CIs",
            ],
            "metricsFile": "/data/hotel-cancellations-metrics.json",
            "metricsSha256": sha256_file(METRICS_PATH),
            "analysisHashes": {
                "analyze.py": sha256_file(Path(__file__).resolve().with_name("analyze.py")),
                "check.py": sha256_file(Path(__file__).resolve().with_name("check.py")),
                "check.sql": sha256_file(Path(__file__).resolve().with_name("check.sql")),
                "publish.py": sha256_file(Path(__file__).resolve()),
                "PLAN.md": sha256_file(Path(__file__).resolve().with_name("PLAN.md")),
            },
        },
        "artifacts": artifacts,
        "artifactHashes": artifact_hashes,
        "evidenceBoundary": "Historical PMS booking logs for two Portuguese hotels (2015-07 to 2017-08). Omits checkout abandoners and room costs, so it cannot estimate causal price elasticity or realized net revenue lift without a controlled checkout experiment.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote charts and manifest:", MANIFEST_PATH)


if __name__ == "__main__":
    main()
