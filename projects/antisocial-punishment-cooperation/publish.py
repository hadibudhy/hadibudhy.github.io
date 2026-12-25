"""Generate 4 publication-grade PNG visuals and schema-v2 evidence manifest."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

from chart_theme import (  # noqa: E402
    ACCENT,
    BORDER,
    DPI,
    FIGSIZE,
    HIGHLIGHT,
    INK,
    MUTED,
    OBSERVED_FILL,
    PANEL,
    PAPER,
    SECONDARY,
    WARNING,
    WARNING_FILL,
    add_header,
    add_source,
    style_axis,
    style_figure,
)

METRICS_PATH = REPO_ROOT / "public" / "data" / "antisocial-punishment-cooperation-metrics.json"
MANIFEST_PATH = REPO_ROOT / "public" / "data" / "evidence" / "antisocial-punishment-cooperation.json"
IMAGES_DIR = REPO_ROOT / "public" / "images"

IMG_REGIME = IMAGES_DIR / "antisocial-punishment-regime-gap.png"
IMG_SYSTEMS = IMAGES_DIR / "antisocial-punishment-systems-game.png"
IMG_DYNAMICS = IMAGES_DIR / "antisocial-punishment-dynamics.png"
IMG_SEGMENTS = IMAGES_DIR / "antisocial-punishment-segments.png"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_regime_gap_chart(metrics: dict[str, Any]) -> None:
    cities = sorted(metrics["cities"], key=lambda r: r["late_payoff_gain"])
    traj = metrics["period_trajectories"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Punishment Hurts 13 of 16 Cities Early, Then Splits Two Regimes",
        f"Left: Early (rounds 1–5) vs Late (rounds 6–10) net payoff gain (P − N)  ·  Right: 10-round net payoff path and Round 10 cliff",
    )

    # Left panel: Dumbbell chart across 16 cities
    ax1 = fig.add_axes([0.145, 0.14, 0.355, 0.68])
    style_axis(ax1, grid_axis="x")
    y = np.arange(len(cities))
    early = [c["early_payoff_gain"] for c in cities]
    late = [c["late_payoff_gain"] for c in cities]
    names = [c["city"] for c in cities]

    ax1.axvline(0, color=INK, linestyle="--", linewidth=1.1, zorder=2)
    for yi, e, l, c in zip(y, early, late, cities):
        col = SECONDARY if c["regime"] == "Civic" else HIGHLIGHT
        ax1.plot([e, l], [yi, yi], color=col, linewidth=2.0, alpha=0.75, zorder=3)
    ax1.scatter(early, y, color=WARNING, s=44, zorder=4, label="Early (rounds 1–5)")
    ax1.scatter(late, y, color=ACCENT, s=52, zorder=5, label="Late (rounds 6–10)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=8.4)
    ax1.set_xlim(-19.5, 7.2)
    ax1.set_xlabel("Net payoff gain: Punishment − No punishment (tokens)")
    ax1.set_title("16-City Horizon Flip (1/16 → 9/16 profitable)", fontsize=10.8, color=INK, pad=10, loc="left")
    ax1.legend(frameon=False, fontsize=8.0, loc="lower right")

    # Right panel: Period trajectories for Civic vs Retaliatory regimes
    ax2 = fig.add_axes([0.575, 0.14, 0.385, 0.68])
    style_axis(ax2, grid_axis="y")
    periods = np.arange(1, 11)

    def _series(regime: str, exp: str) -> list[float]:
        rows = sorted(
            [r for r in traj if r["regime"] == regime and r["experiment"] == exp],
            key=lambda r: r["period"],
        )
        return [r["mean_net_payoff"] for r in rows]

    c_n = _series("Civic (9 cities)", "N-experiment")
    c_p = _series("Civic (9 cities)", "P-experiment")
    r_n = _series("Retaliatory (7 cities)", "N-experiment")
    r_p = _series("Retaliatory (7 cities)", "P-experiment")

    ax2.plot(periods, c_n, color=SECONDARY, linestyle="--", linewidth=1.8, marker="o", markersize=4, label="Civic — No punishment (N)")
    ax2.plot(periods, c_p, color=SECONDARY, linewidth=2.5, marker="o", markersize=5, label="Civic — Punishment (P)")
    ax2.plot(periods, r_n, color=HIGHLIGHT, linestyle="--", linewidth=1.8, marker="s", markersize=4, label="Retaliatory — No punishment (N)")
    ax2.plot(periods, r_p, color=HIGHLIGHT, linewidth=2.5, marker="s", markersize=5, label="Retaliatory — Punishment (P)")

    ax2.annotate(
        "Civic overtakes N\n(round 5+)",
        xy=(6, c_p[5]), xytext=(3.1, 29.0),
        fontsize=7.8, fontweight="bold", color=SECONDARY,
        arrowprops=dict(arrowstyle="->", color=SECONDARY, lw=1.0),
    )
    ax2.annotate(
        "Round 10\nend-game cliff",
        xy=(10, c_p[9]), xytext=(7.2, 20.4),
        fontsize=7.8, fontweight="bold", color=WARNING,
        bbox=dict(boxstyle="round,pad=0.2", fc=WARNING_FILL, ec=WARNING, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=WARNING, lw=1.0),
    )
    ax2.set_xticks(periods)
    ax2.set_ylim(9.8, 31.5)
    ax2.set_xlabel("Game round (1–10)")
    ax2.set_ylabel("Mean net payoff (tokens / player / round)")
    ax2.set_title("Diverging Payoff Trajectories by Regime", fontsize=10.8, color=INK, pad=10, loc="left")
    ax2.legend(frameon=False, fontsize=7.3, loc="lower center", ncol=2)

    add_source(fig, "Herrmann, Thöni & Gächter (2008), Science 319, 1362–1367 (21,960 player-periods, 1,120 participants).")
    fig.savefig(IMG_REGIME, dpi=DPI)
    plt.close(fig)


def build_systems_and_game_chart(metrics: dict[str, Any]) -> None:
    cells = {(c["role"].startswith("Cooperator"), c["punished"]): c for c in metrics["dynamic_transitions"]["cells"]}
    fr_dc = cells[(False, True)]["delta_contrib"]["mean"]
    co_dc = cells[(True, True)]["delta_contrib"]["mean"]
    co_pun = cells[(True, True)]["next_pun_sent"]["mean"]
    fr_pun = cells[(False, True)]["next_pun_sent"]["mean"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Feedback Loops and 4× Punishment Cost Flip the Strategic Equilibrium",
        "Left: Causal loop diagram linking observed round-to-round choices  ·  Right: Exact stage-game payoffs (n = 4, MPCR = 0.4)",
    )

    # Left: Causal Loop Diagram
    ax1 = fig.add_axes([0.045, 0.11, 0.52, 0.72])
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.axis("off")

    def _node(x: float, y: float, w: float, h: float, title: str, sub: str, fc: str, ec: str) -> None:
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.025", facecolor=fc, edgecolor=ec, lw=1.4, zorder=3)
        ax1.add_patch(patch)
        ax1.text(x + w / 2, y + h * 0.63, title, fontsize=8.8, fontweight="bold", color=INK, ha="center", va="center", zorder=4, parse_math=False)
        ax1.text(x + w / 2, y + h * 0.30, sub, fontsize=7.4, color=MUTED, ha="center", va="center", zorder=4, parse_math=False)

    def _arr(x1: float, y1: float, x2: float, y2: float, color: str, rad: float = 0.0, label: str = "", lx: float = 0, ly: float = 0) -> None:
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=5,head_width=3",
            color=color, lw=1.5, zorder=2,
        )
        ax1.add_patch(arr)
        if label:
            ax1.text(lx, ly, label, fontsize=7.1, fontweight="bold", color=color, ha="center", va="center",
                     bbox=dict(boxstyle="round,pad=0.14", fc=PAPER, ec=color, lw=0.6), zorder=5, parse_math=False)

    # Top loop: Balancing Civic Loop (B1) — return arc curves cleanly ABOVE row 1
    _node(0.03, 0.61, 0.27, 0.22, "Free-riding detected", "contrib < peer avg", OBSERVED_FILL, SECONDARY)
    _node(0.37, 0.61, 0.27, 0.22, "Prosocial sanction", "costs 1, hits 3", OBSERVED_FILL, SECONDARY)
    _node(0.71, 0.61, 0.26, 0.22, "Cooperation rises", f"d_contrib = {fr_dc:+.2f}", OBSERVED_FILL, SECONDARY)
    _arr(0.31, 0.72, 0.36, 0.72, SECONDARY)
    _arr(0.65, 0.72, 0.70, 0.72, SECONDARY)
    _arr(0.84, 0.84, 0.16, 0.84, SECONDARY, rad=0.14, label="B1 · Balancing civic loop (fewer defectors)", lx=0.50, ly=0.925)

    # Bottom loop: Reinforcing Retaliation Spiral (R1) — return arc curves cleanly BELOW row 2
    _node(0.03, 0.17, 0.27, 0.22, "Cooperator hit", "antisocial sanction", WARNING_FILL, HIGHLIGHT)
    _node(0.37, 0.17, 0.27, 0.22, "Retaliation spikes", f"next pun = {co_pun:.2f} (+139%)", WARNING_FILL, HIGHLIGHT)
    _node(0.71, 0.17, 0.26, 0.22, "Withdrawal", f"d_contrib = {co_dc:+.2f}", WARNING_FILL, HIGHLIGHT)
    _arr(0.31, 0.28, 0.36, 0.28, HIGHLIGHT)
    _arr(0.65, 0.28, 0.70, 0.28, HIGHLIGHT)
    _arr(0.84, 0.16, 0.16, 0.16, HIGHLIGHT, rad=-0.14, label="R1 · Reinforcing retaliation spiral (4x deadweight)", lx=0.50, ly=0.075)

    # Cross-link from Prosocial sanction -> Retaliation (completely unobstructed middle lane!)
    _arr(0.505, 0.60, 0.505, 0.40, WARNING, rad=0.0, label=f"Free-riders also retaliate ({fr_pun:.2f} next pun)", lx=0.505, ly=0.50)

    ax1.text(0.02, 0.99, "Observed Behavioral Feedback Loops", fontsize=11.0, fontweight="bold", color=INK, va="top", parse_math=False)
    ax1.text(0.02, 0.01, "Note: Solid links denote observed t -> t+1 patterns; causal intent is unobserved.", fontsize=7.1, color=MUTED, va="bottom", parse_math=False)

    # Right: Payoff Matrix (Symmetric 2-Action Representation vs 3 Others)
    ax2 = fig.add_axes([0.60, 0.15, 0.365, 0.67])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    ax2.text(0.0, 1.0, "Stage-Game Payoffs (Tokens / Round)", fontsize=11.0, fontweight="bold", color=INK, va="top", parse_math=False)

    # Table 1: Without Punishment (N-experiment)
    ax2.text(0.0, 0.90, "No Punishment (N) — Nash Equilibrium at (0, 0)", fontsize=8.4, fontweight="bold", color=ACCENT, va="top", parse_math=False)
    rows_n = [
        ("Player \\ Others", "All Free-Ride (0)", "All Cooperate (20)"),
        ("Free-Ride (c=0)", "20.0  (Nash)", "44.0  (Temptation)"),
        ("Cooperate (c=20)", "8.0   (Sucker)", "32.0  (Social Opt.)"),
    ]
    cell_h, cell_ws = 0.105, [0.34, 0.33, 0.33]
    xs = [0.0, 0.34, 0.67]
    for r_idx, row in enumerate(rows_n):
        yt = 0.74 - r_idx * cell_h
        for c_idx, txt in enumerate(row):
            fc = PANEL if r_idx == 0 or c_idx == 0 else (WARNING_FILL if (r_idx == 1 and c_idx == 1) else (OBSERVED_FILL if (r_idx == 2 and c_idx == 2) else PAPER))
            fw = "bold" if (r_idx == 0 or c_idx == 0 or (r_idx == 1 and c_idx == 1) or (r_idx == 2 and c_idx == 2)) else "normal"
            rect = plt.Rectangle((xs[c_idx], yt), cell_ws[c_idx], cell_h, facecolor=fc, edgecolor=BORDER, lw=0.9)
            ax2.add_patch(rect)
            ax2.text(xs[c_idx] + cell_ws[c_idx] / 2, yt + cell_h / 2, txt, fontsize=7.6, fontweight=fw, color=INK, ha="center", va="center", parse_math=False)

    # Table 2: Payoff Formula With Costly Punishment (P-experiment)
    ax2.text(0.0, 0.45, "With Punishment (P) — 1:3 Fee-to-Fine Ratio", fontsize=8.4, fontweight="bold", color=HIGHLIGHT, va="top", parse_math=False)
    box_p = FancyBboxPatch((0.0, 0.04), 0.995, 0.35, boxstyle="round,pad=0.015,rounding_size=0.02", facecolor=PAPER, edgecolor=BORDER, lw=1.0)
    ax2.add_patch(box_p)
    lines = (
        "Net payoff = 20 - c_i + 0.4*(c_i + sum(c_other))\n"
        "                    - 1*(pun_sent) - 3*(pun_rec)\n\n"
        "Deadweight loss per punishment token:\n"
        "  1 (sender) + 3 (target) = 4 tokens destroyed\n\n"
        "Total destroyed across 33,600 P-dyads:\n"
        "  Prosocial:   46,548 tokens (60.6%)\n"
        "  Antisocial:  30,288 tokens (39.4%)"
    )
    ax2.text(0.04, 0.355, lines, fontsize=7.9, color=INK, va="top", ha="left", linespacing=1.42, fontfamily="monospace", parse_math=False)

    add_source(fig, "Exact PGG payoffs & dynamic transition estimates from Herrmann, Thöni & Gächter (2008) (10,080 P-transitions).")
    fig.savefig(IMG_SYSTEMS, dpi=DPI)
    plt.close(fig)


def build_dynamics_chart(metrics: dict[str, Any]) -> None:
    cells = metrics["dynamic_transitions"]["cells"]
    cities = metrics["cities"]
    corr = metrics["correlations"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Antisocial Punishment Reverses Incentives and Predicts 91% of Payoff Loss",
        "Left: Round t → t+1 response by role & sanction status (95% matching-group bootstrap CI)  ·  Right: 16-city punishment vs payoff gain",
    )

    # Left: Asymmetric response (delta contrib)
    ax1 = fig.add_axes([0.075, 0.21, 0.39, 0.58])
    style_axis(ax1, grid_axis="y")
    labels = ["Free-rider\nNot punished", "Free-rider\nPunished", "Cooperator\nNot punished", "Cooperator\nPunished"]
    means = [c["delta_contrib"]["mean"] for c in cells]
    lo_err = [c["delta_contrib"]["mean"] - c["delta_contrib"]["ci_low"] for c in cells]
    hi_err = [c["delta_contrib"]["ci_high"] - c["delta_contrib"]["mean"] for c in cells]
    colors = [BORDER, SECONDARY, ACCENT, HIGHLIGHT]

    ax1.axhline(0, color=INK, linestyle="--", linewidth=1.0, zorder=2)
    bars = ax1.bar(labels, means, yerr=[lo_err, hi_err], color=colors, width=0.58, capsize=4, zorder=3)
    for bar, m in zip(bars, means):
        offset = 0.28 if m >= 0 else -0.45
        ax1.text(bar.get_x() + bar.get_width() / 2, m + offset, f"{m:+.2f}", ha="center", va="bottom" if m >= 0 else "top", fontsize=9.2, fontweight="bold", color=INK)
    ax1.set_ylim(-2.5, 4.1)
    ax1.set_ylabel("Next-round contribution change (tokens)")
    ax1.set_title("Asymmetric Response to Punishment (t → t+1)", fontsize=10.8, color=INK, pad=10, loc="left")
    ax1.tick_params(axis="x", labelsize=8.4)
    fig.text(
        0.075, 0.085,
        "CR1 cluster-OLS interaction (Cooperator × Punished): -1.73 tokens (t = -6.30, p < 0.001). Controls: period, peer avg, city FE, order.",
        fontsize=7.6, color=MUTED, parse_math=False,
    )

    # Right: 16-city scatter (antisocial pun vs net payoff gain) colored by Rule of Law
    ax2 = fig.add_axes([0.555, 0.21, 0.40, 0.58])
    style_axis(ax2, grid_axis="both")
    xs = np.array([c["anti_pun_mean"] for c in cities])
    ys = np.array([c["payoff_gain"] for c in cities])
    rol = np.array([c["rule_of_law"] for c in cities])
    sc = ax2.scatter(xs, ys, c=rol, cmap="RdYlGn", vmin=-1.3, vmax=2.0, s=95, edgecolors=INK, linewidths=0.7, zorder=4)
    cbar = fig.colorbar(sc, ax=ax2, pad=0.02, aspect=24)
    cbar.set_label("World Bank Rule of Law", fontsize=8.4, color=MUTED)
    cbar.ax.tick_params(labelsize=7.8, colors=MUTED)

    # OLS trend line
    m, b = np.polyfit(xs, ys, 1)
    x_line = np.linspace(xs.min(), xs.max(), 50)
    ax2.plot(x_line, m * x_line + b, color=INK, linestyle="--", linewidth=1.2, alpha=0.7, zorder=3)
    ax2.axhline(0, color=MUTED, linewidth=0.9, zorder=2)

    label_targets = {
        "Boston": (0.17, 2.8),
        "Copenhagen": (0.28, 1.4),
        "Zurich": (0.31, -1.6),
        "Istanbul": (0.10, -5.8),
        "Minsk": (0.58, -5.6),
        "Samara": (0.68, -8.3),
        "Riyadh": (0.76, -10.8),
        "Athens": (0.80, -13.6),
        "Muscat": (0.97, -16.8),
    }
    for c in cities:
        if c["city"] in label_targets:
            tx, ty = label_targets[c["city"]]
            ax2.annotate(
                c["city"],
                xy=(c["anti_pun_mean"], c["payoff_gain"]),
                xytext=(tx, ty),
                fontsize=7.6,
                color=INK,
                fontweight="bold" if c["city"] in {"Boston", "Athens", "Muscat"} else "normal",
                arrowprops=dict(arrowstyle="-", color=BORDER, lw=0.7),
            )

    r_val = corr["anti_pun_vs_payoff_gain"]["pearson_r"]
    rho_val = corr["anti_pun_vs_payoff_gain"]["spearman_rho"]
    ax2.text(
        0.55, 0.87,
        f"r = {r_val:.3f}  (R² = {r_val**2:.2f})\nρ = {rho_val:.3f}  (n = 16 cities)",
        transform=ax2.transAxes, fontsize=8.1, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.25", fc=PAPER, ec=BORDER, lw=0.8),
    )
    ax2.set_xlim(-0.02, 1.32)
    ax2.set_ylim(-18.2, 4.5)
    ax2.set_xlabel("Mean antisocial punishment sent (tokens / dyad)")
    ax2.set_ylabel("10-round net payoff gain (P − N)")
    ax2.set_title("Antisocial Punishment vs Welfare Loss", fontsize=10.8, color=INK, pad=10, loc="left")

    add_source(fig, "Cluster bootstrap (2,000 resamples over 288 matching groups); Rule of Law index bundled in Herrmann et al. (2008).")
    fig.savefig(IMG_DYNAMICS, dpi=DPI)
    plt.close(fig)


def build_segments_and_counterfactual_chart(metrics: dict[str, Any]) -> None:
    arch = metrics["archetypes"]["groups"]
    cf = metrics["counterfactual"]["regimes"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Retaliatory Cities Have 2.6× More Retaliators; Bans Alone Are Not Enough",
        "Left: Participant archetypes across regimes (n = 1,120; K-Means k=4 silhouette = 0.43)  ·  Right: Exact accounting counterfactual (P − N)",
    )

    # Left: Grouped bar chart of behavioral archetype shares by regime
    ax1 = fig.add_axes([0.075, 0.21, 0.41, 0.58])
    style_axis(ax1, grid_axis="y")
    names = [g["archetype"].replace(" / ", " /\n").replace(" ", "\n", 1) if " / " not in g["archetype"] else "Passive /\nOpportunistic" for g in arch]
    civic_s = [g["civic_share_pct"] for g in arch]
    retal_s = [g["retaliatory_share_pct"] for g in arch]
    x = np.arange(len(arch))
    w = 0.36
    b1 = ax1.bar(x - w / 2, civic_s, w, color=SECONDARY, label="Civic (9 cities)", zorder=3)
    b2 = ax1.bar(x + w / 2, retal_s, w, color=HIGHLIGHT, label="Retaliatory (7 cities)", zorder=3)
    for bar, v in zip(b1, civic_s):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.1, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=SECONDARY)
    for bar, v in zip(b2, retal_s):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.1, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=HIGHLIGHT)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=8.2)
    ax1.set_ylim(0, 58)
    ax1.set_ylabel("Share of participants (%)")
    ax1.set_title("Behavioral Archetypes by Regime (MECE)", fontsize=10.8, color=INK, pad=10, loc="left")
    ax1.legend(frameon=False, fontsize=8.2, loc="upper left")

    # Right: Counterfactual net payoff gain vs N (actual vs removing antisocial DWL)
    ax2 = fig.add_axes([0.565, 0.21, 0.395, 0.58])
    style_axis(ax2, grid_axis="y")
    rx = np.arange(len(cf))
    actual_g = [r["gain_vs_n_actual"] for r in cf]
    no_anti_g = [r["gain_vs_n_no_anti_accounting"] for r in cf]
    rlabels = [r["regime"].replace(" (", "\n(") for r in cf]

    ax2.axhline(0, color=INK, linestyle="--", linewidth=1.1, zorder=2)
    ba = ax2.bar(rx - w / 2, actual_g, w, color=HIGHLIGHT, label="Actual P − N (10-round avg)", zorder=3)
    bn = ax2.bar(rx + w / 2, no_anti_g, w, color=ACCENT, label="Accounting bound: 0 antisocial pun.*", zorder=3)
    for bar, v in zip(ba, actual_g):
        ax2.text(bar.get_x() + bar.get_width() / 2, v - 0.35 if v < 0 else v + 0.25, f"{v:+.2f}", ha="center", va="top" if v < 0 else "bottom", fontsize=9.0, fontweight="bold", color=HIGHLIGHT)
    for bar, v in zip(bn, no_anti_g):
        ax2.text(bar.get_x() + bar.get_width() / 2, v - 0.35 if v < 0 else v + 0.25, f"{v:+.2f}", ha="center", va="top" if v < 0 else "bottom", fontsize=9.0, fontweight="bold", color=ACCENT)

    ax2.set_xticks(rx)
    ax2.set_xticklabels(rlabels, fontsize=9.0)
    ax2.set_ylim(-11.8, 3.2)
    ax2.set_ylabel("Net payoff gain vs No Punishment (tokens)")
    ax2.set_title("Does Blocking Antisocial Punishment Suffice?*", fontsize=10.8, color=INK, pad=10, loc="left")
    ax2.legend(frameon=False, fontsize=8.0, loc="lower left")

    fig.text(
        0.565, 0.08,
        "*Accounting bound removes direct 4× deadweight from antisocial punishment only,\n  holding contributions fixed. Prosocial enforcement still costs 5.5 tokens/round in Retaliatory cities.",
        fontsize=7.4, color=MUTED, linespacing=1.32, parse_math=False,
    )

    add_source(fig, "Participant classification & accounting bounds computed in projects/antisocial-punishment-cooperation/analyze.py.")
    fig.savefig(IMG_SEGMENTS, dpi=DPI)
    plt.close(fig)


def write_manifest(metrics: dict[str, Any]) -> None:
    artifacts = [
        "/images/antisocial-punishment-regime-gap.png",
        "/images/antisocial-punishment-systems-game.png",
        "/images/antisocial-punishment-dynamics.png",
        "/images/antisocial-punishment-segments.png",
    ]
    hashes = {a: _sha256(REPO_ROOT / "public" / a.lstrip("/")) for a in artifacts}
    manifest = {
        "schemaVersion": 2,
        "caseId": "antisocial-punishment-cooperation",
        "status": "verified",
        "source": {
            "name": metrics["source"]["name"],
            "citation": metrics["source"]["citation"],
            "url": metrics["source"]["archive_url"],
            "license": metrics["source"]["license"],
            "sha256": {
                metrics["source"]["zip_file"]: metrics["source"]["zip_sha256"],
                metrics["source"]["csv_file"]: metrics["source"]["csv_sha256"],
            },
            "rows": metrics["audit"]["dyadic_rows"],
        },
        "validation": {
            "sqlCrossCheck": "projects/antisocial-punishment-cooperation/check.py (21 exact checks)",
            "checks": [
                "dyadic_balance_3_per_player_period",
                "within_subject_matched_sensitivity_1076",
                "sequence_order_secseq_check",
                "matching_group_cluster_bootstrap_2000",
                "cr1_cluster_robust_ols_controls",
                "duckdb_sql_21_exact_matches",
            ],
        },
        "artifacts": artifacts,
        "artifactHashes": hashes,
        "evidenceBoundary": (
            "All game payoffs, horizon flips, dynamic t->t+1 transitions, CR1 cluster-robust OLS "
            "coefficients, correlations, and MECE archetype shares come from the real peer-reviewed "
            "Herrmann, Thoni & Gachter (2008) laboratory dataset (65,880 dyads, 1,120 university "
            "students, 16 cities). Behavioral/psychological interpretations describe observable choice "
            "patterns rather than measured internal emotions, and the asymmetric-ban counterfactual is "
            "an exact static accounting bound holding contributions fixed."
        ),
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    build_regime_gap_chart(metrics)
    build_systems_and_game_chart(metrics)
    build_dynamics_chart(metrics)
    build_segments_and_counterfactual_chart(metrics)
    write_manifest(metrics)
    print(f"Generated 4 PNG artifacts and schema-v2 manifest at {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
