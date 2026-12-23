"""Generate 3 evidence graphics and schema-v2 manifest for the Zambia pricing experiment."""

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

METRICS_PATH = ROOT / "public" / "data" / "zambia-pricing-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "zambia-pricing-experiment.json"
SOURCES_JSON = ROOT / "analysis_data" / "portfolio-sources" / "sources.json"

IMG_UPTAKE = ROOT / "public" / "images" / "zambia-pricing-uptake.png"
IMG_STATED = ROOT / "public" / "images" / "zambia-pricing-stated-vs-observed.png"
IMG_SUBGROUP = ROOT / "public" / "images" / "zambia-pricing-subgroups-context.png"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_uptake(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.05, 1.05]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.065, right=0.965, top=0.80, bottom=0.16, wspace=0.32)

    arms = metrics["phase2Arms"]
    x = np.arange(len(arms))
    rates = np.array([a["uptakePct"] for a in arms])
    lo = rates - np.array([a["ciLowPct"] for a in arms])
    hi = np.array([a["ciHighPct"] for a in arms]) - rates

    ct.style_axis(ax1, "y")
    colors = [ct.BORDER, ct.SECONDARY, ct.ACCENT, ct.HIGHLIGHT]
    ax1.bar(x, rates, width=0.56, color=colors, edgecolor=ct.INK, linewidth=0.6, zorder=2)
    ax1.errorbar(x, rates, yerr=[lo, hi], fmt="none", ecolor=ct.INK, elinewidth=1.4, capsize=5, zorder=3)
    for xi, a in zip(x, arms):
        ax1.text(xi, a["ciHighPct"] + 2.4, f"{a['uptakePct']:.1f}%\n({a['purchased']}/{a['households']})",
                 ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=ct.INK)
    ax1.set_xticks(x)
    ax1.set_xticklabels([
        f"{a['discount']}\n({a['effectivePriceZmw']} ZMW net)" for a in arms
    ], fontsize=8.6)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Household purchase uptake (%)")
    ax1.set_title("Discrete arm uptake with 95% Wilson CIs", loc="left", fontsize=11.5, color=ct.INK, pad=10)

    comps = metrics["pairwiseComparisons"][::-1]
    y2 = np.arange(len(comps))
    diffs = np.array([c["diffPp"] for c in comps])
    c_lo = diffs - np.array([c["ciLowPp"] for c in comps])
    c_hi = np.array([c["ciHighPp"] for c in comps]) - diffs
    ct.style_axis(ax2, "x")
    ax2.axvline(0, color=ct.BORDER, linewidth=1.1, linestyle="--")
    c_colors = [ct.HIGHLIGHT if c["fromArm"] == "20% off" and c["toArm"] == "80% off" else ct.ACCENT for c in comps]
    ax2.errorbar(diffs, y2, xerr=[c_lo, c_hi], fmt="o", color=ct.INK, ecolor=ct.ACCENT,
                 elinewidth=2.0, capsize=5, markersize=7, zorder=3)
    for yi, c, col in zip(y2, comps, c_colors):
        ax2.scatter([c["diffPp"]], [yi], color=col, s=60, zorder=4)
        ax2.text(c["diffPp"], yi + 0.22, f"+{c['diffPp']:.1f} pp [{c['ciLowPp']:+.1f}, {c['ciHighPp']:+.1f}]",
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=col)
    ax2.set_yticks(y2)
    ax2.set_yticklabels([f"{c['toArm']} vs {c['fromArm']}" for c in comps], fontsize=8.8)
    ax2.set_xlim(-12, 88)
    ax2.set_ylim(-0.6, 3.7)
    ax2.set_xlabel("Absolute uptake difference (percentage points, Newcombe-Wilson 95% CI)")
    ax2.set_title("Pairwise and overall treatment contrasts", loc="left", fontsize=11.5, color=ct.INK, pad=10)

    ct.add_header(
        fig,
        "Higher randomized discounts sharply raised household uptake (30.0% to 97.5%)",
        "LSHTM Zambia Phase 2 (n = 160 households; effective price = 250 ZMW list x (1 - discount) - 50 ZMW gift)",
    )
    ct.add_source(fig, "LSHTM Zambia handwashing pricing experiment Phase 2 (CC BY 4.0). Trend z = 6.87, p < 1e-11; 80% off = 0 ZMW out-of-pocket.")
    fig.savefig(IMG_UPTAKE, dpi=ct.DPI)
    plt.close(fig)


def plot_stated_vs_observed(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.15, 0.95]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.065, right=0.965, top=0.80, bottom=0.15, wspace=0.32)

    rows = metrics["statedWtpAudit"]["curveComparison"]
    x = np.arange(len(rows))
    obs = [r["observedUptakePct"] for r in rows]
    naive = [r["naiveStatedCompletePct"] for r in rows]
    low = [r["sensitivityLowerPct"] for r in rows]
    high = [r["sensitivityUpperPct"] for r in rows]

    ct.style_axis(ax1, "y")
    w = 0.34
    ax1.bar(x - w / 2, obs, width=w, color=ct.ACCENT, label="Observed randomized uptake (n=39-41/arm)")
    ax1.bar(x + w / 2, naive, width=w, color=ct.HIGHLIGHT, alpha=0.85, label="Naive stated WTP >= price (n=149 complete)")
    ax1.errorbar(x + w / 2, naive,
                 yerr=[np.maximum(0, np.array(naive) - np.array(low)), np.maximum(0, np.array(high) - np.array(naive))],
                 fmt="none", ecolor=ct.INK, elinewidth=1.3, capsize=4, label="Sensitivity bounds (MNAR + boundary No)")
    for xi, o, nv in zip(x, obs, naive):
        ax1.text(xi - w / 2, o + 2.0, f"{o:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=ct.ACCENT)
        ax1.text(xi + w / 2, max(nv, high[xi]) + 2.0, f"{nv:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=ct.HIGHLIGHT)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{r['effectivePriceZmw']} ZMW\n({r['discount']})" for r in rows], fontsize=8.7)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Share willing / purchasing (%)")
    ax1.set_title("Naive stated WTP overstates uptake at 50-150 ZMW", loc="left", fontsize=11.5, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", fontsize=8.0)

    audit = metrics["statedWtpAudit"]
    cats = [
        "Non-buyers:\nstated == offer\nprice (rejected)",
        "Non-buyers:\nstated > offer\nprice (declined)",
        "Buyers:\nmissing stated\nWTP (MNAR)",
        "Buyers:\nstated < offer\nprice",
    ]
    vals = [
        audit["nonBuyersStatedEqEffectivePrice"],
        audit["nonBuyersStatedGtEffectivePrice"],
        audit["missingAmongBuyers"],
        audit["buyersStatedLtEffectivePrice"],
    ]
    y2 = np.arange(len(cats))[::-1]
    ct.style_axis(ax2, "x")
    bar_cols = [ct.HIGHLIGHT, ct.WARNING, ct.ACCENT, ct.BORDER]
    ax2.barh(y2, vals, height=0.55, color=bar_cols)
    for yi, v in zip(y2, vals):
        ax2.text(v + 0.6, yi, f"{v} hh", va="center", ha="left", fontsize=9.0, fontweight="bold", color=ct.INK)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(cats, fontsize=8.8)
    ax2.set_xlim(0, 29)
    ax2.set_xlabel("Household count (out of 160)")
    ax2.set_title("Why stated WTP cannot replace randomized offers", loc="left", fontsize=11.5, color=ct.INK, pad=10)

    ct.add_header(
        fig,
        "Stated willingness to pay overstated uptake by up to +30.4 pp",
        "Complete-case stated WTP (n = 149) omits 11 buyers (MNAR) and treats 27 non-buyers as willing to buy",
    )
    ct.add_source(fig, "LSHTM Zambia Phase 2 (n = 160). Missingness concentrated in buyers: 11/101 vs 0/59 non-buyers (Fisher p = 0.0074).")
    fig.savefig(IMG_STATED, dpi=ct.DPI)
    plt.close(fig)


def plot_subgroups_and_context(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.15, 0.95]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.065, right=0.965, top=0.80, bottom=0.15, wspace=0.30)

    comm_arms = metrics["communitySubgroups"]["arms"]
    arm_order = ["20% off", "40% off", "60% off", "80% off"]
    x1 = np.arange(len(arm_order))
    george = [next(r for r in comm_arms if r["community"] == "George" and r["discount"] == a) for a in arm_order]
    matero = [next(r for r in comm_arms if r["community"] == "Matero" and r["discount"] == a) for a in arm_order]

    ct.style_axis(ax1, "y")
    for offset, rows, label, col in [
        (-0.15, george, "George (n=80)", ct.ACCENT),
        (0.15, matero, "Matero (n=80)", ct.HIGHLIGHT),
    ]:
        rates = np.array([r["uptakePct"] for r in rows])
        lo = rates - np.array([r["ciLowPct"] for r in rows])
        hi = np.array([r["ciHighPct"] for r in rows]) - rates
        ax1.errorbar(x1 + offset, rates, yerr=[lo, hi], fmt="o", color=col, ecolor=col,
                     elinewidth=1.8, capsize=4.5, markersize=7, label=label)
        for xi, r in zip(x1 + offset, rows):
            y_lbl = r["ciHighPct"] + 2.8 if offset < 0 else max(3.0, r["ciLowPct"] - 3.6)
            ax1.text(xi, y_lbl, f"{r['purchased']}/{r['households']}",
                     ha="center", va="center", fontsize=8.0, fontweight="bold", color=col)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([f"{a}\n({george[i]['effectivePriceZmw']} ZMW)" for i, a in enumerate(arm_order)], fontsize=8.5)
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Purchase uptake (%) with 95% Wilson CI")
    ax1.set_title(f"Exploratory community arms (interaction p = {metrics['communitySubgroups']['interactionPValue']:.2f})",
                  loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", fontsize=8.5)

    p1 = metrics["phase1Context"]["arms"]
    x2 = np.arange(len(p1))
    r2 = np.array([a["uptakePct"] for a in p1])
    lo2 = r2 - np.array([a["ciLowPct"] for a in p1])
    hi2 = np.array([a["ciHighPct"] for a in p1]) - r2
    ct.style_axis(ax2, "y")
    ax2.bar(x2, r2, width=0.52, color=[ct.BORDER, ct.SECONDARY, ct.ACCENT], edgecolor=ct.INK, linewidth=0.6)
    ax2.errorbar(x2, r2, yerr=[lo2, hi2], fmt="none", ecolor=ct.INK, elinewidth=1.4, capsize=5)
    for xi, a in zip(x2, p1):
        ax2.text(xi, a["ciHighPct"] + 2.5, f"{a['uptakePct']:.1f}%\n({a['purchased']}/{a['households']})",
                 ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=ct.INK)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([a["discount"] for a in p1], fontsize=9.0)
    ax2.set_ylim(0, 114)
    ax2.set_ylabel("Purchase uptake (%)")
    ax2.set_title("Phase 1 context (n = 60, 3-product choice)", loc="left", fontsize=11.0, color=ct.INK, pad=10)

    ct.add_header(
        fig,
        "Community differences are underpowered; Phase 1 confirms direction only",
        "George vs Matero cell intervals overlap at n = 19-21/cell (left); Phase 1 (n = 60) used a different choice set (right)",
    )
    ct.add_source(fig, "LSHTM Zambia Phase 2 (n = 160) & Phase 1 (n = 60, CC BY 4.0). Phase 1 excluded from pooling due to design differences.")
    fig.savefig(IMG_SUBGROUP, dpi=ct.DPI)
    plt.close(fig)


def main() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    sources = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))

    plot_uptake(metrics)
    plot_stated_vs_observed(metrics)
    plot_subgroups_and_context(metrics)

    artifacts = [
        "/images/zambia-pricing-uptake.png",
        "/images/zambia-pricing-stated-vs-observed.png",
        "/images/zambia-pricing-subgroups-context.png",
    ]
    artifact_hashes = {
        "/images/zambia-pricing-uptake.png": sha256_file(IMG_UPTAKE),
        "/images/zambia-pricing-stated-vs-observed.png": sha256_file(IMG_STATED),
        "/images/zambia-pricing-subgroups-context.png": sha256_file(IMG_SUBGROUP),
    }

    manifest = {
        "schemaVersion": 2,
        "caseId": "zambia-pricing-experiment",
        "status": "verified",
        "source": {
            "publisher": "London School of Hygiene & Tropical Medicine (LSHTM) Data Compass",
            "name": "Zambia household handwashing facility randomized pricing experiment (Phase 1 & Phase 2)",
            "url": "https://datacompass.lshtm.ac.uk/id/eprint/5121/",
            "paperUrl": "https://journals.plos.org/water/article?id=10.1371/journal.pwat.0000583",
            "license": "CC BY 4.0",
            "sha256": sources["zambia-phase2.csv"]["sha256"],
            "phase1Sha256": sources["zambia-phase1.csv"]["sha256"],
            "rows": 160,
            "phase1Rows": 60,
            "grain": "One row per unique household (hhid) assigned to discrete discount offers in George and Matero, Lusaka, Zambia.",
            "analysisPeriod": ["Phase 1 (n=60)", "Phase 2 (n=160)"],
        },
        "validation": {
            "checks": [
                "Verified SHA-256 digests of zambia-phase1.csv and zambia-phase2.csv against sources.json",
                "Verified 160 unique household IDs in Phase 2 and unequal randomized arm counts (40, 39, 41, 40)",
                "Verified 50 ZMW gift identity (effective_price = 250*(1-discount) - 50) across all 160 rows",
                "Independently verified arm rates, stated_wtp audit, community cells, and Phase 1 in DuckDB SQL",
            ],
            "metricsFile": "/data/zambia-pricing-metrics.json",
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
        "evidenceBoundary": "Experimental household purchase uptake under four subsidized offers with a 50 ZMW gift in two Lusaka communities. Does not measure revenue, unit margin, retention, or retail demand.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote charts and manifest:", MANIFEST_PATH)


if __name__ == "__main__":
    main()
