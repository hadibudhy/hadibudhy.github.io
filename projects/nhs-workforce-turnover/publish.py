"""Generate evidence charts and schema-v2 manifest for NHS workforce turnover."""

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

METRICS_PATH = ROOT / "public" / "data" / "nhs-workforce-turnover-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "nhs-workforce-turnover.json"
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"

IMG_REBOUND = ROOT / "public" / "images" / "nhs-turnover-rebound.png"
IMG_MIX = ROOT / "public" / "images" / "nhs-turnover-mix-adjustment.png"
IMG_AGE_BT = ROOT / "public" / "images" / "nhs-turnover-age-backtest.png"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_rebound(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.05, 1.15]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.065, right=0.965, top=0.80, bottom=0.14, wspace=0.38)

    # Left panel: 17-year national FTE vs HC rate
    series = metrics["nationalSeries"]
    xs = np.arange(len(series))
    labels = [s["label"] for s in series]
    fte_rates = [s["fteRatePct"] for s in series]
    hc_rates = [s["hcRatePct"] for s in series]

    ct.style_axis(ax1, "y")
    ax1.plot(xs, hc_rates, color=ct.BORDER, linewidth=1.8, linestyle="--", label="Headcount (HC)")
    ax1.plot(xs, fte_rates, color=ct.ACCENT, linewidth=2.6, marker="o", markersize=4.5, label="Full-time equiv. (FTE)")
    ax1.scatter([12, 15, 16], [fte_rates[12], fte_rates[15], fte_rates[16]], color=[ct.WARNING, ct.SECONDARY, ct.HIGHLIGHT], zorder=5, s=48)
    ax1.annotate("2021-22 peak\n12.04% FTE", xy=(12, fte_rates[12]), xytext=(8.0, 12.65),
                 fontsize=8.5, color=ct.WARNING, fontweight="bold",
                 arrowprops={"arrowstyle": "-", "color": ct.WARNING, "lw": 0.9})
    ax1.annotate("2025-26 uptick\n9.78% (+0.38 pp)", xy=(16, fte_rates[16]), xytext=(13.1, 11.55),
                 fontsize=8.5, color=ct.HIGHLIGHT, fontweight="bold",
                 arrowprops={"arrowstyle": "-", "color": ct.HIGHLIGHT, "lw": 0.9})
    ax1.set_xticks([0, 4, 8, 12, 16])
    ax1.set_xticklabels([labels[i] for i in (0, 4, 8, 12, 16)], fontsize=9)
    ax1.set_ylim(7.8, 13.4)
    ax1.set_ylabel("Annual leaver rate (%)")
    ax1.set_title("17-year NHS England annual turnover", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", fontsize=8.5)

    # Right panel: 2024-25 -> 2025-26 YoY shift (pp) by staff group
    sgs = sorted(metrics["staffGroupRebound"], key=lambda r: r["rateDeltaPp"])
    short_names = {
        "Support to ambulance staff": "Support to ambulance",
        "Hotel, property & estates": "Hotel, property & estates",
        "HCHS doctors - All grades": "HCHS doctors (all grades)",
        "Support to ST&T staff": "Support to ST&T",
        "Midwives": "Midwives",
        "Nurses & health visitors": "Nurses & health visitors",
        "Support to doctors, nurses & midwives": "Support to clinical",
        "Ambulance staff": "Ambulance staff",
        "Scientific, therapeutic & technical staff": "ST&T staff",
        "Central functions": "Central functions",
        "Senior managers": "Senior managers",
        "Managers": "Managers",
    }
    y = np.arange(len(sgs))
    deltas = [r["rateDeltaPp"] for r in sgs]
    colors = [
        ct.HIGHLIGHT if r["mainStaffGroup"] == "NHS infrastructure support" and r["rateDeltaPp"] > 1.0
        else (ct.ACCENT if r["rateDeltaPp"] >= 0 else ct.SECONDARY)
        for r in sgs
    ]
    ct.style_axis(ax2, "x")
    ax2.axvline(0, color=ct.BORDER, linewidth=1.0)
    ax2.barh(y, deltas, color=colors, height=0.66)
    ax2.set_yticks(y)
    ax2.set_yticklabels([short_names.get(r["staffGroup"], r["staffGroup"]) for r in sgs], fontsize=8.5)
    ax2.set_xlim(-0.9, 5.4)
    ax2.set_xlabel("2024-25 to 2025-26 change (percentage points)")
    ax2.set_title("Management & central roles drove 53.6% of net rise", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    for yi, d in zip(y, deltas):
        offset = 0.08 if d >= 0 else -0.08
        ha = "left" if d >= 0 else "right"
        ax2.text(d + offset, yi, f"{d:+.2f}", va="center", ha=ha, fontsize=8.5,
                 color=ct.HIGHLIGHT if d > 1.0 else ct.INK, fontweight="bold" if d > 1.0 else "normal")

    ct.add_header(
        fig,
        "Corporate & management roles drove the 2025-26 turnover uptick",
        "NHS England HCHS annual FTE leaver rate (Sep-09 to Sep-26) and 2024-25 vs 2025-26 shift by staff group",
    )
    ct.add_source(fig, "NHS England HCHS Workforce Turnover Statistics (Sep 2026 release, Turnover 1). Excludes doctor sub-grades to avoid double counting.")
    fig.savefig(IMG_REBOUND, dpi=ct.DPI)
    plt.close(fig)


def plot_mix_adjustment(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.0, 1.15]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.13, right=0.965, top=0.80, bottom=0.14, wspace=0.35)

    # Left panel: Cluster comparison (4 provider clusters + ICB separated)
    clusters = metrics["providerBenchmark"]["clusters"]
    order = ["Ambulance", "Acute", "Community Provider Trust", "Mental Health"]
    cl_map = {c["cluster"]: c for c in clusters}
    y = np.arange(len(order))
    crude = [cl_map[c]["crudeRatePct"] for c in order]
    expected = [cl_map[c]["expectedFromMixPct"] for c in order]
    labels = ["Ambulance\n(10 trusts)", "Acute\n(133 trusts)", "Community\n(12 trusts)", "Mental Health\n(46 trusts)"]

    ct.style_axis(ax1, "x")
    ax1.barh(y - 0.17, expected, height=0.32, color=ct.BORDER, label="Expected from staff mix")
    ax1.barh(y + 0.17, crude, height=0.32, color=[ct.SECONDARY, ct.ACCENT, ct.WARNING, ct.HIGHLIGHT], label="Observed crude rate")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9)
    ax1.set_xlim(0, 13.0)
    ax1.set_ylim(-0.65, 3.85)
    ax1.set_xlabel("Annual FTE leaver rate (%)")
    ax1.set_title("Provider clusters: mix vs within-group gap", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    for yi, c_val, e_val in zip(y, crude, expected):
        ax1.text(c_val + 0.15, yi + 0.17, f"{c_val:.2f}%", va="center", fontsize=8.5, fontweight="bold", color=ct.INK)
        ax1.text(e_val + 0.15, yi - 0.17, f"{e_val:.2f}%", va="center", fontsize=8.2, color=ct.MUTED)
    ax1.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.0, 1.01), ncol=2, fontsize=8.2)

    # Right panel: Top 10 flagged provider trusts (crude vs expected)
    top = metrics["providerBenchmark"]["topFlaggedTrusts"][:8][::-1]
    y2 = np.arange(len(top))
    ct.style_axis(ax2, "x")
    for yi, r in zip(y2, top):
        ax2.plot([r["expectedFromMixPct"], r["crudeRatePct"]], [yi, yi], color=ct.HIGHLIGHT, linewidth=2.2, zorder=2)
        ax2.scatter([r["expectedFromMixPct"]], [yi], color=ct.MUTED, s=42, zorder=3, label="Expected" if yi == 0 else "")
        ax2.scatter([r["crudeRatePct"]], [yi], color=ct.HIGHLIGHT, s=55, zorder=4, label="Observed" if yi == 0 else "")
        ax2.text(r["crudeRatePct"] + 0.35, yi, f"+{r['excessPp']:.1f} pp", va="center", fontsize=8.2, fontweight="bold", color=ct.HIGHLIGHT)
    ax2.set_yticks(y2)
    ax2.set_yticklabels([f"{r['code']} ({r['cluster'].split()[0]})" for r in top], fontsize=8.8)
    ax2.set_xlim(6.5, 27.5)
    ax2.set_xlabel("Annual FTE leaver rate (%)")
    ax2.set_title("Top mix-adjusted excess trusts (25 >= +2.0 pp)", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="lower right", fontsize=8.5)

    ct.add_header(
        fig,
        "Within-group leaving explains 80% of the Mental Health vs Acute gap",
        "Indirect staff-mix standardization across 201 matched NHS provider trusts (Sep-25 to Sep-26, excl. Resident doctors)",
    )
    ct.add_source(fig, "NHS England Turnover Benchmarking (Sep 2026). Excluded from provider ranking: 30 matched ICBs (34.44% FTE) and 18 unmatched restructuring orgs.")
    fig.savefig(IMG_MIX, dpi=ct.DPI)
    plt.close(fig)


def plot_age_and_backtest(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.05, 1.05]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.065, right=0.965, top=0.80, bottom=0.14, wspace=0.30)

    # Left panel: Age-band U-curve
    ages = metrics["ageBand25_26"]
    x1 = np.arange(len(ages))
    rates = [a["fteRate26Pct"] for a in ages]
    labels = [a["ageBand"].replace(" to ", "-").replace(" and over", "+") for a in ages]
    bar_colors = [ct.HIGHLIGHT if r > 15 else (ct.ACCENT if r > 7 else ct.SECONDARY) for r in rates]
    ct.style_axis(ax1, "y")
    ax1.bar(x1, rates, color=bar_colors, width=0.6)
    ax1.axhline(metrics["nationalSeries"][-1]["fteRatePct"], color=ct.MUTED, linestyle="--", linewidth=1.1)
    ax1.text(2.4, 10.3, "National mean 9.78%", fontsize=8.2, color=ct.MUTED)
    for xi, a in zip(x1, ages):
        ax1.text(xi, a["fteRate26Pct"] + 0.45, f"{a['fteRate26Pct']:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=ct.INK)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(0, 26.5)
    ax1.set_ylabel("2025-26 FTE leaver rate (%)")
    ax1.set_title("Turnover follows a U-shaped age curve", loc="left", fontsize=11.5, color=ct.INK, pad=10)

    # Right panel: 5-year rolling forecast backtest
    bt = metrics["backtest"]["years"]
    x2 = np.arange(len(bt))
    w1 = [y["wape1YrPct"] for y in bt]
    w3 = [y["wape3YrPct"] for y in bt]
    ct.style_axis(ax2, "y")
    ax2.bar(x2 - 0.18, w1, width=0.35, color=ct.ACCENT, label=f"1-yr persistence (pooled {metrics['backtest']['pooledWape1YrPct']:.2f}%)")
    ax2.bar(x2 + 0.18, w3, width=0.35, color=ct.BORDER, edgecolor=ct.MUTED, label=f"3-yr trailing mean (pooled {metrics['backtest']['pooledWape3YrPct']:.2f}%)")
    for xi, v1, v3 in zip(x2, w1, w3):
        ax2.text(xi - 0.18, v1 + 0.35, f"{v1:.1f}%", ha="center", va="bottom", fontsize=8.0, color=ct.ACCENT, fontweight="bold")
        ax2.text(xi + 0.18, v3 + 0.35, f"{v3:.1f}%", ha="center", va="bottom", fontsize=8.0, color=ct.MUTED)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([y["label"] for y in bt], fontsize=9)
    ax2.set_ylim(0, 22.5)
    ax2.set_ylabel("Pooled FTE-weighted WAPE (%)")
    ax2.set_title("5-year holdout backtest (77 region x staff series)", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper right", fontsize=8.3)

    ct.add_header(
        fig,
        "Early-career & retirement bands dominate; regime shifts limit multi-year smoothing",
        "2025-26 England FTE turnover by age band (left) and one-step-ahead WAPE across 5 holdout years (right)",
    )
    ct.add_source(fig, "NHS England HCHS Turnover Statistics (Sep 2026, Turnover 1 & 2). Backtest covers 7 regions x 11 non-overlapping staff groups.")
    fig.savefig(IMG_AGE_BT, dpi=ct.DPI)
    plt.close(fig)


def main() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))

    plot_rebound(metrics)
    plot_mix_adjustment(metrics)
    plot_age_and_backtest(metrics)

    artifacts = [
        "/images/nhs-turnover-rebound.png",
        "/images/nhs-turnover-mix-adjustment.png",
        "/images/nhs-turnover-age-backtest.png",
    ]
    artifact_hashes = {
        "/images/nhs-turnover-rebound.png": sha256_file(IMG_REBOUND),
        "/images/nhs-turnover-mix-adjustment.png": sha256_file(IMG_MIX),
        "/images/nhs-turnover-age-backtest.png": sha256_file(IMG_AGE_BT),
    }

    manifest = {
        "schemaVersion": 2,
        "caseId": "nhs-workforce-turnover",
        "status": "verified",
        "source": {
            "publisher": "NHS England",
            "name": "NHS HCHS Workforce Statistics, Turnover & Turnover Benchmarking (September 2026)",
            "url": sources["nhs-turnover.zip"]["url"],
            "benchmarkUrl": sources["nhs-benchmark.zip"]["url"],
            "license": "UK Open Government Licence",
            "sha256": sources["nhs-turnover.zip"]["sha256"],
            "benchmarkSha256": sources["nhs-benchmark.zip"]["sha256"],
            "rows": sum(metrics["sources"]["rowCounts"].values()),
            "grain": "17 annual England/region/staff-group/grade/age/nationality tables plus Sep-26 organization annual and monthly benchmarking.",
            "analysisPeriod": ["2009-09", "2026-09"],
        },
        "validation": {
            "checks": [
                "Verified SHA-256 digests of both pinned NHS England ZIP archives against sources.json",
                "Verified key uniqueness, zero non-numeric suppression, and numerator/denominator reconciliation across all 5 CSVs",
                "Separated 30 matched ICBs and 18 unmatched restructuring orgs from 201 matched NHS provider trusts",
                "Independently verified national series and 201-provider cluster mix decomposition in DuckDB SQL",
            ],
            "metricsFile": "/data/nhs-workforce-turnover-metrics.json",
            "metricsSha256": sha256_file(METRICS_PATH),
            "analysisHashes": {
                "analyze.py": sha256_file(Path(__file__).resolve().with_name("analyze.py")),
                "check.py": sha256_file(Path(__file__).resolve().with_name("check.py")),
                "publish.py": sha256_file(Path(__file__).resolve()),
                "PLAN.md": sha256_file(Path(__file__).resolve().with_name("PLAN.md")),
            },
        },
        "artifacts": artifacts,
        "artifactHashes": artifact_hashes,
        "evidenceBoundary": "Aggregate observational workforce turnover counts from NHS England HCHS releases. Does not track individual departures, causal drivers, or intervention outcomes.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote charts and manifest:", MANIFEST_PATH)


if __name__ == "__main__":
    main()
