"""Generate 3 evidence charts and schema-v2 manifest for bank-telemarketing-targeting."""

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

METRICS_PATH = ROOT / "public" / "data" / "bank-telemarketing-metrics.json"
MANIFEST_PATH = ROOT / "public" / "data" / "evidence" / "bank-telemarketing-targeting.json"
INVENTORY_JSON = ROOT / "analysis_data" / "inventory.json"

IMG_REGIME = ROOT / "public" / "images" / "bank-telemarketing-regime.png"
IMG_SIMPSON = ROOT / "public" / "images" / "bank-telemarketing-simpson-leakage.png"
IMG_WALK = ROOT / "public" / "images" / "bank-telemarketing-walkforward.png"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plot_regime(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.35, 0.90]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.068, right=0.955, top=0.80, bottom=0.18, wspace=0.34)

    ms = metrics["monthlySeries"]
    x = np.arange(len(ms))
    calls_k = np.array([m["calls"] / 1000.0 for m in ms])
    rates = np.array([m["conversionRatePct"] for m in ms])

    ct.style_axis(ax1, "y")
    ax1.bar(x, calls_k, width=0.72, color=ct.BORDER, edgecolor=ct.MUTED, linewidth=0.3, label="Outbound calls (thousands)")
    ax1.set_ylabel("Monthly calls (thousands)", color=ct.MUTED)
    ax1.set_ylim(0, 9.2)
    tick_idx = [0, 4, 8, 12, 16, 20, 25]
    ax1.set_xticks(tick_idx)
    ax1.set_xticklabels([ms[i]["ym"] for i in tick_idx], fontsize=8.0, rotation=20, ha="right")
    ax1.set_title("Monthly call volume fell as conversion surged", loc="left", fontsize=11.0, color=ct.INK, pad=10)

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["left"].set_visible(False)
    ax1b.spines["right"].set_color(ct.ACCENT)
    ax1b.plot(x, rates, color=ct.ACCENT, linewidth=2.2, marker="o", markersize=3.8, label="Subscription rate (%)")
    ax1b.set_ylabel("Subscription rate (%)", color=ct.ACCENT)
    ax1b.tick_params(axis="y", colors=ct.ACCENT, labelsize=9.0)
    ax1b.set_ylim(0, 72)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1b.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, frameon=False, loc="upper left", fontsize=8.0)

    yr_rows = metrics["yearlyRegime"]
    x2 = np.arange(len(yr_rows))
    w = 0.27
    conv = [r["conversionRatePct"] for r in yr_rows]
    ps_share = [r["priorSuccessSharePct"] for r in yr_rows]
    eur_x10 = [r["avgEuribor3m"] * 10.0 for r in yr_rows]

    ct.style_axis(ax2, "y")
    ax2.bar(x2 - w, conv, width=w, color=ct.ACCENT, label="Conversion rate (%)")
    ax2.bar(x2, ps_share, width=w, color=ct.SECONDARY, label="Prior-success share (%)")
    ax2.bar(x2 + w, eur_x10, width=w, color=ct.HIGHLIGHT, label="Euribor 3m (×10)")
    for xi, r in zip(x2, yr_rows):
        ax2.text(xi - w, r["conversionRatePct"] + 1.4, f"{r['conversionRatePct']:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=ct.ACCENT)
        ax2.text(xi, r["priorSuccessSharePct"] + 1.4, f"{r['priorSuccessSharePct']:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=ct.SECONDARY)
        ax2.text(xi + w, r["avgEuribor3m"] * 10.0 + 1.4, f"{r['avgEuribor3m']:.2f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=ct.HIGHLIGHT)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"{r['year']}\n({r['calls']:,} calls)" for r in yr_rows], fontsize=8.5)
    ax2.set_ylim(0, 62)
    ax2.set_ylabel("Percentage / scaled rate")
    ax2.set_title("Rates fell while prior-success share surged", loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper left", fontsize=7.8)

    ct.add_header(
        fig,
        "Conversion jumped from 4.8% to 52.1% as rates fell and lists shrank",
        "UCI Bank Marketing (41,188 calls, 2008-05 to 2010-11). Chronology reconstructed from month order.",
    )
    ct.add_source(fig, "Moro, Cortez & Rita (2014), UCI Bank Marketing (CC BY 4.0).")
    fig.savefig(IMG_REGIME, dpi=ct.DPI)
    plt.close(fig)


def plot_simpson_and_leakage(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.08, 1.02]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.068, right=0.965, top=0.80, bottom=0.17, wspace=0.30)

    cs = metrics["campaignSimpson"]
    bands = [r["campBand"] for r in cs["pooled"]]
    x1 = np.arange(len(bands))
    ct.style_axis(ax1, "y")
    series = [
        ("2008 (n = 27,690)", cs["byYear"]["2008"], ct.BORDER, "--", "s"),
        ("Pooled (all years)", cs["pooled"], ct.INK, "-", "o"),
        ("2009 (n = 11,440)", cs["byYear"]["2009"], ct.SECONDARY, "-", "^"),
        ("2010 (n = 2,058)", cs["byYear"]["2010"], ct.HIGHLIGHT, "-", "D"),
    ]
    for label, rows, col, ls, mk in series:
        vals = [r["conversionRatePct"] for r in rows]
        ax1.plot(x1, vals, color=col, linestyle=ls, marker=mk, linewidth=2.0, markersize=5.5, label=label)
        if "2009" in label:
            va_end, y_end = "bottom", vals[-1] + 1.0
        elif "Pooled" in label:
            va_end, y_end = "center", vals[-1] + 0.1
        elif "2008" in label:
            va_end, y_end = "top", vals[-1] - 0.8
        else:
            va_end, y_end = "center", vals[-1]
        ax1.text(x1[-1] + 0.08, y_end, f"{vals[-1]:.1f}%", va=va_end, ha="left", fontsize=7.8, fontweight="bold", color=col if col != ct.BORDER else ct.MUTED)
        ax1.text(x1[0] - 0.08, vals[0], f"{vals[0]:.1f}%", va="center", ha="right", fontsize=7.5, color=col if col != ct.BORDER else ct.MUTED)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(bands, fontsize=9.0)
    ax1.set_xlim(-0.55, 4.65)
    ax1.set_ylim(0, 72)
    ax1.set_xlabel("Campaign contact count (attempts)")
    ax1.set_ylabel("Subscription rate (%)")
    ax1.set_title("Repeat-contact drop differs sharply by year", loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper left", ncol=2, fontsize=7.6)

    rc = metrics["randomCvIllusion"]
    wf = metrics["walkForwardBacktest"]["models"]
    labels = ["Client-only\nHGB", "Pre-call\n+ macro HGB", "Leaky\n+ duration HGB*"]
    rand_vals = [rc["clientOnlyHgb"]["rocAuc"], rc["preCallMacroHgb"]["rocAuc"], rc["leakyDurationMacroHgb"]["rocAuc"]]
    wf_vals = [wf["preDialHgb"]["pooledRocAuc"], wf["preDialPlusMacroHgb"]["pooledRocAuc"], wf["leakyDurationHgb"]["pooledRocAuc"]]

    x2 = np.arange(len(labels))
    w = 0.34
    ct.style_axis(ax2, "y")
    ax2.bar(x2 - w / 2, rand_vals, width=w, color=ct.HIGHLIGHT, label="Random 5-fold CV")
    ax2.bar(x2 + w / 2, wf_vals, width=w, color=ct.ACCENT, label="19-mo walk-forward (PoolAUC)")
    for xi, rv, wv in zip(x2, rand_vals, wf_vals):
        ax2.text(xi - w / 2, rv + 0.013, f"{rv:.3f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=ct.HIGHLIGHT)
        ax2.text(xi + w / 2, wv + 0.013, f"{wv:.3f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=ct.ACCENT)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(labels, fontsize=8.8)
    ax2.set_ylim(0.45, 1.03)
    ax2.set_ylabel("ROC-AUC")
    ax2.set_title("Random CV hides macro failure and leakage", loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper left", fontsize=8.1)

    ct.add_header(
        fig,
        "Simpson's paradox and random CV distort repeat-call and macro signals",
        "Within 2008, 6+ calls convert 0.5 pp below 1 call (left). Macro HGB drops 0.201 AUC out-of-time (right).",
    )
    ct.add_source(fig, "Moro, Cortez & Rita (2014), UCI Bank Marketing (CC BY 4.0). *duration is unknown before dialing.")
    fig.savefig(IMG_SIMPSON, dpi=ct.DPI)
    plt.close(fig)


def plot_walkforward(metrics: dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=ct.FIGSIZE, gridspec_kw={"width_ratios": [1.08, 1.02]})
    ct.style_figure(fig)
    fig.subplots_adjust(left=0.068, right=0.965, top=0.80, bottom=0.17, wspace=0.30)

    wf = metrics["walkForwardBacktest"]["models"]
    items = [
        ("3-field\nrule", wf["simpleRule"], ct.SECONDARY),
        ("Pre-dial\nLogistic", wf["preDialLogistic"], ct.ACCENT),
        ("Pre-dial\nHGB", wf["preDialHgb"], ct.ACCENT),
        ("Pre-dial\n+ campaign", wf["preDialPlusCampaignHgb"], ct.BORDER),
        ("Macro\n+ client HGB", wf["preDialPlusMacroHgb"], ct.HIGHLIGHT),
    ]
    x1 = np.arange(len(items))
    w = 0.36
    pool = [it[1]["pooledRocAuc"] for it in items]
    wm = [it[1]["withinMonthRocAuc"] for it in items]
    cols = [it[2] for it in items]

    ct.style_axis(ax1, "y")
    ax1.bar(x1 - w / 2, pool, width=w, color=cols, edgecolor=ct.INK, linewidth=0.5, label="Pooled AUC (19 months)")
    ax1.bar(x1 + w / 2, wm, width=w, color=cols, alpha=0.55, edgecolor=ct.INK, linewidth=0.5, hatch="//", label="Within-month AUC")
    for xi, pv, wv in zip(x1, pool, wm):
        ax1.text(xi - w / 2, pv + 0.011, f"{pv:.3f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=ct.INK)
        ax1.text(xi + w / 2, wv + 0.011, f"{wv:.3f}", ha="center", va="bottom", fontsize=7.5, color=ct.MUTED)
    ax1.set_xticks(x1)
    ax1.set_xticklabels([it[0] for it in items], fontsize=8.2)
    ax1.set_ylim(0.50, 0.78)
    ax1.set_ylabel("Walk-forward ROC-AUC (2009–2010)")
    ax1.set_title("Simple 3-field rule tops every pre-dial model", loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax1.legend(frameon=False, loc="upper right", fontsize=8.0)

    mq = metrics["walkForwardBacktest"]["monthlyQueueCapture"]
    tiers = ["top10", "top20", "top30"]
    tier_labels = ["Top 10%\n(1,349 calls)", "Top 20%\n(2,700 calls)", "Top 30%\n(4,049 calls)"]
    x2 = np.arange(len(tiers))
    wt = 0.25
    q_series = [
        ("Macro + client HGB", "preDialPlusMacroHgb", ct.HIGHLIGHT, -wt),
        ("Pre-dial HGB", "preDialHgb", ct.ACCENT, 0.0),
        ("3-field rule", "simpleRule", ct.SECONDARY, wt),
    ]
    ct.style_axis(ax2, "y")
    for label, key, col, off in q_series:
        vals = [mq[t][key]["capturePct"] for t in tiers]
        prec = [mq[t][key]["precisionPct"] for t in tiers]
        ax2.bar(x2 + off, vals, width=wt, color=col, edgecolor=ct.INK, linewidth=0.4, label=label)
        for xi, v, p in zip(x2 + off, vals, prec):
            ax2.text(xi, v + 0.9, f"{v:.1f}%\n({p:.0f}%)", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=ct.INK)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(tier_labels, fontsize=8.5)
    ax2.set_ylim(0, 50)
    ax2.set_xlabel("Monthly dial queue size (summed over 19 months)")
    ax2.set_ylabel("Share of subscriptions captured (%)")
    ax2.set_title("3-field rule beats ML across monthly dial queues", loc="left", fontsize=11.0, color=ct.INK, pad=10)
    ax2.legend(frameon=False, loc="upper left", fontsize=8.0)

    ct.add_header(
        fig,
        "A 3-field contact rule beats ML across 19 future months",
        "Expanding walk-forward test: 2009-01 to 2010-11 (n = 13,498 calls, 3,301 subscriptions, 24.5% actual).",
    )
    ct.add_source(fig, "Moro, Cortez & Rita (2014), UCI Bank Marketing (CC BY 4.0). Rule uses poutcome × age_band × contact.")
    fig.savefig(IMG_WALK, dpi=ct.DPI)
    plt.close(fig)


def main() -> None:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    inventory = json.loads(INVENTORY_JSON.read_text(encoding="utf-8"))
    src_sha = next(item["sha256"] for item in inventory if item["name"] == "bank_marketing")

    plot_regime(metrics)
    plot_simpson_and_leakage(metrics)
    plot_walkforward(metrics)

    artifacts = [
        "/images/bank-telemarketing-regime.png",
        "/images/bank-telemarketing-simpson-leakage.png",
        "/images/bank-telemarketing-walkforward.png",
    ]
    artifact_hashes = {
        "/images/bank-telemarketing-regime.png": sha256_file(IMG_REGIME),
        "/images/bank-telemarketing-simpson-leakage.png": sha256_file(IMG_SIMPSON),
        "/images/bank-telemarketing-walkforward.png": sha256_file(IMG_WALK),
    }

    manifest = {
        "schemaVersion": 2,
        "caseId": "bank-telemarketing-targeting",
        "status": "verified",
        "source": {
            "publisher": "UCI Machine Learning Repository (Moro, Cortez & Rita, 2014)",
            "name": "Bank Marketing Dataset (bank-additional-full.csv)",
            "url": "https://archive.ics.uci.edu/dataset/222/bank+marketing",
            "paperUrl": "https://doi.org/10.1016/j.dss.2014.03.001",
            "license": "CC BY 4.0",
            "sha256": src_sha,
            "rows": metrics["source"]["rawRows"],
            "grain": "One row per outbound bank marketing phone call in chronological order (2008-05 to 2010-11).",
            "analysisPeriod": [metrics["source"]["periodStart"], metrics["source"]["periodEnd"]],
        },
        "validation": {
            "checks": [
                "Checked SHA-256 hash of bank_marketing.zip against analysis_data/inventory.json",
                "Reconstructed 26 active calendar months from chronological month order (2008-05 to 2010-11)",
                "Flagged 12 exact duplicate rows, 39,673 pdays=999 sentinels, and 4 zero-duration rows",
                "Reproduced raw counts, yearly regime, poutcome, Simpson's paradox, and walk-forward window in DuckDB SQL",
                "Compared random 5-fold CV against a 19-month expanding walk-forward test with month-stratified bootstrap CIs",
            ],
            "metricsFile": "/data/bank-telemarketing-metrics.json",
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
        "evidenceBoundary": "Historical outbound call logs from one Portuguese bank (2008-05 to 2010-11). Logs omit agent costs, deposit balances, opt-outs, and uncalled prospects. This study cannot estimate net deposit profit or causal lift without a live holdout test.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Wrote charts and manifest:", MANIFEST_PATH)


if __name__ == "__main__":
    main()
