"""Publish aggregate evidence and figures only after the raw SQL check passes."""
import json
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

from prepare import BUILD, ROOT, REVISION, HASHES, digest, require, save_json

sys.path.insert(0, str(ROOT))
from scripts.chart_theme import (ACCENT, CANVAS, DPI, HIGHLIGHT, INK, MUTED, SECONDARY,
                                 WIDE_SIZE, add_header, add_source, style_axis, style_figure)

PUBLIC = ROOT / "public"
METRICS = PUBLIC / "data/fresh-retail-metrics.json"
MANIFEST = PUBLIC / "data/evidence/fresh-retail.json"
BASE = "https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K"
HERE = Path(__file__).parent


def canvas(title, subtitle, source, horizontal=False):
    fig, ax = plt.subplots(figsize=WIDE_SIZE, facecolor=CANVAS)
    style_figure(fig)
    style_axis(ax, grid_axis="x" if horizontal else "y")
    fig.subplots_adjust(left=.18 if horizontal else .105, right=.96, bottom=.18, top=.76)
    add_header(fig, title, subtitle)
    add_source(fig, "Dingdong-Inc · FreshRetailNet-50K (CC BY 4.0)  /  " + source)
    return fig, ax


def save(fig, name):
    path = f"/images/fresh-retail-{name}.png"
    fig.savefig(PUBLIC / path[1:], dpi=DPI, metadata={"Software": "FreshRetailNet portfolio analysis"})
    plt.close(fig)
    return path


def hours_chart(data):
    audit = data["audit"]["eval"]
    counts = np.array(audit["hours"]["flags"][6:22]) - audit["dayCounts"][2]
    require(counts.sum() == data["final"]["targetHours"], "Hourly coverage does not reconcile.")
    share = counts[10:].sum() / counts.sum()
    x = np.arange(6, 22)
    y = counts / audit["rows"]
    fig, ax = canvas(f"The last six hours held {share:.1%} of partial-day flags",
                     "Share of all 350,000 store–product days with a partial-day flag in each hourly slot",
                     "26 Jun – 2 Jul 2024 · Excludes the flags on days with all 16 slots marked.")
    ax.bar(x, y, width=.78, color=[HIGHLIGHT if h >= 16 else ACCENT for h in x])
    ax.set_xticks(x, [f"{hour:02d}" for hour in x])
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_yticks(np.arange(0, .41, .10))
    ax.set_ylim(0, .40)
    ax.set_xlim(5.4, 21.7)
    ax.set_xlabel("Hour starting (local clock)", labelpad=10)
    ax.axvline(15.5, color=MUTED, linestyle="--", linewidth=1.2)
    ax.text(15.9, .368, "16:00–21:59", color=HIGHLIGHT, weight="bold", fontsize=12)
    for idx in [1, 6, 10, 15]:
        ax.text(x[idx], y[idx]+.011, f"{y[idx]:.1%}", ha="center", weight="bold", color=INK, fontsize=11)
    return save(fig, "timing")


def intervals_chart(data):
    point = data["final"]["intervals"]["model_minus_rule"]
    fig, ax = canvas("The model’s lead is less certain across products",
                     "Model minus 28-day rule · share of partial-day flags covered at 5,000 reviews",
                     "Final week · 2,000 paired cluster resamples per row · Lists held fixed.", True)
    ax.set_yticks([1,0], ["Resample stores", "Resample products"])
    ax.tick_params(axis="y", labelsize=12)
    ax.set_ylim(-.62,1.84)
    ax.set_xlim(-.75,2.85)
    ax.set_xticks([-.5,0,.5,1,1.5,2,2.5])
    ax.axvline(0, color=INK, lw=1.35)
    ax.axvline(1, color=MUTED, lw=1.25, ls="--")
    ax.text(0, 1.65, "No gain", ha="center", color=INK, fontsize=11, backgroundcolor=CANVAS)
    ax.text(1, 1.65, "1-point hurdle", ha="center", color=MUTED, fontsize=11, backgroundcolor=CANVAS)
    ax.set_xlabel("Coverage difference (percentage points) · 95% intervals", labelpad=10)
    for y, key, color in [(1,"store_id",ACCENT), (0,"product_id",HIGHLIGHT)]:
        lo, hi = point[key]
        mid = point["pp"]
        ax.errorbar(mid, y, xerr=[[mid-lo],[hi-mid]], fmt="o", color=color, ms=10, lw=3, capsize=9)
        for val, text_y in [(lo,y+.14),(hi,y+.14),(mid,y-.26)]:
            ax.text(val, text_y, f"{val:+.2f}", weight="bold" if val == mid else "normal",
                    ha="center", color=INK, fontsize=12, backgroundcolor=CANVAS)
    return save(fig, "uncertainty")


def sales_chart(data):
    weeks = data["development"] + [data["final"]]
    fig, ax = canvas("Dropping flagged days raised sales error in all five weeks",
                     "Seven-day forecasts of recorded sales · weighted absolute percentage error (lower is better)",
                     "All 50,000 pairs each week · 06:00–21:59 · Sales are normalized.")
    x = np.arange(len(weeks))
    for offset, method, label, color in [
        (-.18, "mean4", "Same weekday, prior four weeks", ACCENT),
        (.18, "clear4", "Same weekday, flag-free history¹", HIGHLIGHT)
    ]:
        y = [w["sales"]["all"]["scores"][method]["wape"] for w in weeks]
        bars = ax.bar(x+offset, y, width=.34, color=color, label=label)
        ax.bar_label(bars, fmt="%.1f", color=INK, padding=4, fontsize=11)
    ax.legend(loc="upper left", frameon=False, ncols=2, fontsize=11)
    ax.set_ylim(0, 54)
    ax.set_yticks(np.arange(0, 51, 10))
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_xticks(x, ["29 May", "5 Jun", "12 Jun", "19 Jun", "26 Jun · final"])
    ax.axvline(3.5, color=MUTED, ls="--", lw=1)
    ax.set_xlabel("Week starting in 2024     ·     ¹ Falls back to all four when none are flag-free.", labelpad=10)
    return save(fig, "sales-error")


def publish():
    source = BUILD / "results.json"
    validated = json.loads((BUILD / "verified.json").read_text())
    require(digest(source) == validated["resultsSha256"], "Run the SQL check on this analysis before publication.")
    data = json.loads(source.read_text())
    require(data["audit"]["hashes"] == HASHES and data["rule"] == "partial28", "Review the release before publishing.")
    artifacts = [hours_chart(data), intervals_chart(data), sales_chart(data)]
    save_json(METRICS, data)
    manifest = {
        "schemaVersion": 2, "caseId": "fresh-retail", "status": "verified",
        "source": {
            "name": "FreshRetailNet-50K", "publisher": "Dingdong-Inc", "url": BASE,
            "paper": "https://arxiv.org/abs/2505.16319", "license": "CC BY 4.0",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "attribution": "Dingdong-Inc and Wang et al. (2025). Derived weekly rankings, forecasts and graphics by Hadi Budhy.",
            "revision": REVISION, "accessed": "2026-12-18", "sha256": HASHES,
            "period": "2024-03-28 to 2024-07-02", "grain": "One store, product and date with 24 hourly slots",
            "rows": sum(data["audit"][part]["rows"] for part in HASHES), "publicDataOnly": True,
        },
        "validation": {
            "checks": [
                "Pinned source hashes and identical store-product panel across both splits",
                "Complete calendar, category and store mappings, binary flags, nulls and finite numeric inputs",
                "Hourly sales sum to each daily value and flags in slots 6 through 21 match the source count",
                "Four rolling development weeks and a subsequent publisher evaluation week",
                "Independent SQL reconstruction of final-week rule scores, rankings, quotas and sales errors",
                "Paired cluster resampling by store and separately by product with fixed review lists",
            ],
            "duckdb": validated["duckdb"], "matplotlib": mpl.__version__,
            "metricsFile": "/data/fresh-retail-metrics.json", "metricsSha256": digest(METRICS),
            "analysisHashes": {file: digest(HERE / file) for file in
                               ("PLAN.md", "prepare.py", "analyze.py", "check.sql", "check.py", "publish.py")},
        },
        "artifacts": artifacts,
        "artifactHashes": {path: digest(PUBLIC / path[1:]) for path in artifacts},
        "evidenceBoundary": "Offline coverage of flagged hours on partially flagged days and error on normalized observed sales. No measured prevented stockouts, recovered demand, waste, profit or deployment."
    }
    save_json(MANIFEST, manifest)
    print("Wrote metrics, evidence and", len(artifacts), "figures.")


if __name__ == "__main__":
    publish()
