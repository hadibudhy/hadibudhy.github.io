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
    CANVAS,
    DPI,
    FIGSIZE,
    FONT,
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

METRICS_PATH = REPO_ROOT / "public" / "data" / "nyc-mobility-lakehouse-metrics.json"
MANIFEST_PATH = REPO_ROOT / "public" / "data" / "evidence" / "nyc-mobility-lakehouse.json"
IMAGES_DIR = REPO_ROOT / "public" / "images"

IMG_ARCH = IMAGES_DIR / "nyc-mobility-architecture.png"
IMG_DQ = IMAGES_DIR / "nyc-mobility-dq-reconciliation.png"
IMG_BENCH = IMAGES_DIR / "nyc-mobility-benchmarks.png"
IMG_FAULT = IMAGES_DIR / "nyc-mobility-fault-matrix.png"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _draw_box(ax: Any, x: float, y: float, w: float, h: float, title: str, body: str, fc: str = PAPER, ec: str = ACCENT, title_color: str = ACCENT, badge: str | None = None) -> None:
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.015",
        facecolor=fc, edgecolor=ec, linewidth=1.4, zorder=3,
    )
    ax.add_patch(box)
    if badge:
        ax.text(x + 0.014, y + h - 0.028, badge, fontsize=7.8, fontweight="bold", color=title_color, va="top", ha="left", zorder=4, parse_math=False)
        ax.text(x + 0.014, y + h - 0.064, title, fontsize=9.8, fontweight="bold", color=INK, va="top", ha="left", zorder=4, parse_math=False)
        ax.text(x + 0.014, y + h - 0.106, body, fontsize=7.9, color=MUTED, va="top", ha="left", linespacing=1.35, zorder=4, parse_math=False)
    else:
        ax.text(x + w / 2, y + h - 0.032, title, fontsize=10, fontweight="bold", color=INK, va="top", ha="center", zorder=4, parse_math=False)
        ax.text(x + w / 2, y + h - 0.072, body, fontsize=8.1, color=MUTED, va="top", ha="center", linespacing=1.35, zorder=4, parse_math=False)


def _arrow(ax: Any, x1: float, y1: float, x2: float, y2: float, color: str = ACCENT) -> None:
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=color, linewidth=1.4, zorder=2,
    )
    ax.add_patch(arr)


def build_architecture_diagram(metrics: dict[str, Any]) -> None:
    dq = metrics["data_quality"]
    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Nine-Layer Medallion Lakehouse Decouples Storage, Compute, and Control",
        f"Implemented architecture processing {dq['bronze_rows']:,} NYC Yellow Taxi trips (Jan 2025) across {dq['partition_count']} daily ZSTD Parquet partitions",
    )
    ax = fig.add_axes([0.04, 0.08, 0.92, 0.77])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Row 1: Core Data Plane (Layers 1-5)
    y1, h1 = 0.61, 0.30
    w = 0.168
    xs = [0.02, 0.218, 0.416, 0.614, 0.812]

    _draw_box(
        ax, xs[0], y1, w, h1,
        "Data Sources",
        "NYC TLC Parquet\n56.4 MB · 3.48M rows\n\nTaxi Zones CSV\n265 reference zones\nSHA-256 pinned",
        fc=PANEL, ec=BORDER, title_color=MUTED, badge="LAYER 1 · SOURCE",
    )
    _draw_box(
        ax, xs[1], y1, w, h1,
        "Ingestion Layer",
        "Schema contract gate\nExponential retry\nWatermark tracking\n\nAtomic .staging/\n→ os.replace() swap",
        fc=PAPER, ec=ACCENT, title_color=ACCENT, badge="LAYER 2 · INGEST",
    )
    _draw_box(
        ax, xs[2], y1, w, h1,
        "Bronze Storage",
        "Immutable raw copy\nHive pickup_date=\n33 ZSTD Parquet files\n\n52.2 MB total\n96.5% day pruning",
        fc=PAPER, ec=ACCENT, title_color=ACCENT, badge="LAYER 3 · RAW LAKE",
    )
    _draw_box(
        ax, xs[3], y1, w, h1,
        "Silver + Quarantine",
        f"Vendor 1 extra fix\nFlex-Fare preserved\nDeterministic trip_sk\n\n{dq['silver_rows']:,} clean\n{dq['quarantine_rows']:,} quarantined",
        fc=OBSERVED_FILL, ec=SECONDARY, title_color=SECONDARY, badge="LAYER 4 · TRANSFORM",
    )
    _draw_box(
        ax, xs[4], y1, w, h1,
        "Gold Star Schema",
        "fct_trips (partitioned)\ndim_zone (SCD Type 2)\ndim_vendor / payment\n\nDaily zone revenue\nCBD fee audit mart",
        fc=OBSERVED_FILL, ec=SECONDARY, title_color=SECONDARY, badge="LAYER 5 · WAREHOUSE",
    )

    for i in range(4):
        _arrow(ax, xs[i] + w + 0.004, y1 + h1 / 2, xs[i + 1] - 0.004, y1 + h1 / 2, color=ACCENT)

    # Row 2: Control, Quality & Observability Plane (Layers 6-8)
    y2, h2 = 0.29, 0.23
    cw = 0.295
    cxs = [0.02, 0.352, 0.685]
    _draw_box(
        ax, cxs[0], y2, cw, h2,
        "Data Contracts & DQ Gates",
        "Row conservation (Bronze == Silver + Quarantine)\nCore vs metered-only null split · FK checks · Freshness\nMAD daily volume anomaly monitor · Fault-tested (7/7)",
        fc=WARNING_FILL, ec=WARNING, title_color=WARNING, badge="LAYER 6 · QUALITY & VALIDATION",
    )
    _draw_box(
        ax, cxs[1], y2, cw, h2,
        "DAG Orchestrator & Checkpoints",
        "Dependency graph: Bronze → Silver → Gold → DQ\nrun_ledger.json checkpoint resume after crashes\nDate-window backfill (--start-date / --end-date)",
        fc=PAPER, ec=ACCENT, title_color=ACCENT, badge="LAYER 7 · ORCHESTRATION",
    )
    _draw_box(
        ax, cxs[2], y2, cw, h2,
        "Structured Logs & SLA Monitor",
        "Append-only JSONL events (run_id, stage, duration_ms)\nAutomatic secret redaction & root path containment\nStage latency tracking vs dev/prod SLA budgets",
        fc=PANEL, ec=BORDER, title_color=MUTED, badge="LAYER 8 · OBSERVABILITY & SECURITY",
    )

    # Vertical dashed control arrows
    for cx in (0.30, 0.50, 0.70):
        ax.plot([cx, cx], [y2 + h2 + 0.006, y1 - 0.006], color=BORDER, linestyle="--", linewidth=1.1, zorder=1)
    _arrow(ax, cxs[0] + cw + 0.004, y2 + h2 / 2, cxs[1] - 0.004, y2 + h2 / 2, color=MUTED)
    _arrow(ax, cxs[1] + cw + 0.004, y2 + h2 / 2, cxs[2] - 0.004, y2 + h2 / 2, color=MUTED)

    # Row 3: Consumption Plane (Layer 9)
    y3, h3 = 0.03, 0.175
    _draw_box(
        ax, 0.02, y3, 0.96, h3,
        "Consumption & Finance Audit Layer",
        "mart_daily_zone_revenue ($89.0M gross, reversal-tagged)   ·   mart_cbd_congestion_reconciliation ($1.68M net, Jan 4 pre-launch audit)\nIndependent DuckDB SQL check (check.sql, 17/17 exact)   ·   CI pytest suite (10 synthetic + 1 local)   ·   Operational Runbook & ADRs",
        fc=PAPER, ec=ACCENT, title_color=ACCENT, badge="LAYER 9 · CONSUMPTION",
    )
    _arrow(ax, xs[4] + w / 2, y1 - 0.004, xs[4] + w / 2, y3 + h3 + 0.006, color=SECONDARY)
    _arrow(ax, 0.50, y2 - 0.004, 0.50, y3 + h3 + 0.006, color=ACCENT)

    add_source(fig, "Implemented platform modules under projects/nyc-mobility-lakehouse/ (DuckDB 1.5.4 + ZSTD Parquet + Python stdlib).")
    fig.savefig(IMG_ARCH, dpi=DPI)
    plt.close(fig)


def build_dq_reconciliation_chart(metrics: dict[str, Any]) -> None:
    vr = metrics["vendor_reconciliation"]
    dq = metrics["data_quality"]
    cbd = metrics["cbd_rollout"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "Vendor Accounting Fix Raises Match Rate From 8.97% to 99.99%",
        f"Left: Prevents ${vr['vendor1_overcount_prevented_usd']:,.0f} surcharge double-counting  ·  Right: Tracks Jan 5 CBD rollout and Jan 27–31 reversal surge",
    )

    ax1 = fig.add_axes([0.075, 0.17, 0.38, 0.62])
    style_axis(ax1, grid_axis="y")
    labels = ["Vendor 1\n(naive sum)", "Vendor 1\n(normalized)", "Vendor 2\n(additive)"]
    vals = [vr["vendor1_naive_match_pct"], vr["vendor1_norm_match_pct"], vr["vendor2_exact_match_pct"]]
    colors = [HIGHLIGHT, SECONDARY, ACCENT]
    bars = ax1.bar(labels, vals, color=colors, width=0.56, zorder=3)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Metered rows matching total_amount (±$0.02)")
    ax1.set_title("Fare Component Reconciliation (%)", fontsize=11.5, color=INK, pad=10, loc="left")
    for bar, v in zip(bars, vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 2.5, f"{v:.2f}%", ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK)
    ax1.annotate(
        f"${vr['vendor1_overcount_prevented_usd'] / 1e6:.2f}M\novercount\nprevented",
        xy=(1, 99.99), xytext=(0.48, 55),
        ha="center", fontsize=8.8, fontweight="bold", color=HIGHLIGHT,
        bbox=dict(boxstyle="round,pad=0.3", fc=WARNING_FILL, ec=HIGHLIGHT, lw=0.9),
        arrowprops=dict(arrowstyle="->", color=HIGHLIGHT, lw=1.1),
    )

    # Compact contract summary below axis 1
    fig.text(
        0.075, 0.075,
        f"Contract split: {dq['flex_fare_rows']:,} Flex-Fare rows ({dq['flex_fare_pct']}%) kept intact  ·  {dq['quarantine_rows']:,} corrupt rows quarantined ({dq['quarantine_rate_pct']}%)  ·  100% row conservation",
        fontsize=8.2, color=MUTED,
    )

    # Right panel: Jan 5 CBD Congestion Fee daily rollout + Jan 27-31 reversal spike
    ax2 = fig.add_axes([0.54, 0.17, 0.42, 0.62])
    style_axis(ax2, grid_axis="y")
    in_month = [r for r in cbd["daily"] if "2025-01-01" <= r["date"] <= "2025-01-31"]
    days = np.array([int(r["date"].split("-")[2]) for r in in_month])
    net_k = np.array([r["net_cbd_fee"] / 1000.0 for r in in_month])
    revs = np.array([r["reversal_cbd_trips"] for r in in_month])

    bar_colors = [WARNING if d == 4 else (HIGHLIGHT if d >= 27 else ACCENT) for d in days]
    ax2.bar(days, net_k, color=bar_colors, width=0.72, zorder=3)
    ax2.axvline(4.5, color=INK, linestyle="--", linewidth=1.2, zorder=4)
    ax2.text(4.8, 92, "Jan 5\nlaunch", fontsize=8.4, fontweight="bold", color=INK, va="top")

    ax2.annotate(
        f"Jan 4\npre-launch\n{cbd['pre_launch_rows']} trips\n(${cbd['pre_launch_amount_usd']:.2f})",
        xy=(4, 1.0), xytext=(0.45, 58),
        fontsize=6.9, color=WARNING, fontweight="bold", ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.22", fc=WARNING_FILL, ec=WARNING, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=WARNING, lw=1.0),
    )
    ax2.annotate(
        f"Reversal surge\n{revs[26]:,}–{revs[30]:,}/day\n(vs 16–34 earlier)",
        xy=(29, net_k[28]), xytext=(16.5, 85),
        fontsize=7.8, color=HIGHLIGHT, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", fc=WARNING_FILL, ec=HIGHLIGHT, lw=0.8),
        arrowprops=dict(arrowstyle="->", color=HIGHLIGHT, lw=1.0),
    )

    ax2.set_xlim(0.2, 31.8)
    ax2.set_ylim(0, 96)
    ax2.set_xticks([1, 5, 10, 15, 20, 25, 31])
    ax2.set_xlabel("January 2025 pickup day")
    ax2.set_ylabel("Net CBD congestion fee ($K / day)")
    ax2.set_title(f"Daily CBD Fee Net Collection (${cbd['net_revenue_usd'] / 1e6:.2f}M total)", fontsize=11.5, color=INK, pad=10, loc="left")

    add_source(fig, "NYC TLC Yellow Taxi Trip Records (Jan 2025, 3,475,226 raw rows) verified via check.sql.")
    fig.savefig(IMG_DQ, dpi=DPI)
    plt.close(fig)


def build_benchmarks_chart(metrics: dict[str, Any]) -> None:
    b = metrics["benchmarks"]
    fmts = b["storage_formats"]
    ql = b["query_layouts"]
    pr = b["pipeline_refresh"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "ZSTD Parquet Cuts Disk 6.8×; Small Files Slow Scans 8.3×",
        f"Measured local DuckDB {b['environment']['duckdb']} benchmarks on full 3,475,226 rows (median of 3 runs after warm-up)",
    )

    # Left: Storage format footprint (MB)
    ax1 = fig.add_axes([0.16, 0.21, 0.30, 0.57])
    style_axis(ax1, grid_axis="x")
    fmt_labels = [f["format"].replace(" (", "\n(") for f in fmts][::-1]
    fmt_sizes = [f["size_mb"] for f in fmts][::-1]
    fmt_scans = [f["full_scan_ms"] for f in fmts][::-1]
    fmt_colors = [SECONDARY, ACCENT, ACCENT, HIGHLIGHT]
    bars1 = ax1.barh(fmt_labels, fmt_sizes, color=fmt_colors, height=0.58, zorder=3)
    ax1.set_xlim(0, 445)
    ax1.set_xlabel("Disk footprint (MB, full month)")
    ax1.set_title("Storage Format & Scan Speed", fontsize=11.5, color=INK, pad=10, loc="left")
    for bar, sz, ms in zip(bars1, fmt_sizes, fmt_scans):
        ax1.text(sz + 7, bar.get_y() + bar.get_height() / 2, f"{sz:.1f} MB\n({ms:.0f} ms scan)", va="center", ha="left", fontsize=8.1, color=INK)

    # Right: Layout query latency (ms)
    ax2 = fig.add_axes([0.62, 0.21, 0.34, 0.57])
    style_axis(ax2, grid_axis="x")
    layout_labels = [
        f"Compacted 33 files\n(1 day, {ql['bytes_pruned_pct']:.1f}% pruned)",
        "Unpartitioned ZSTD\n(1 day filter scan)",
        "Compacted 33 files\n(full-month scan)",
        f"{ql['small_files_count']} small files\n(1 day pruned)",
        f"{ql['small_files_count']} small files\n(full-month scan)",
    ]
    layout_vals = [
        ql["compacted_33_partitions_single_day_ms"],
        ql["unpartitioned_zstd_single_day_ms"],
        ql["compacted_33_partitions_full_month_ms"],
        ql["small_330_files_single_day_ms"],
        ql["small_330_files_full_month_ms"],
    ]
    layout_colors = [SECONDARY, ACCENT, ACCENT, HIGHLIGHT, HIGHLIGHT]
    bars2 = ax2.barh(layout_labels, layout_vals, color=layout_colors, height=0.58, zorder=3)
    ax2.set_xlim(0, 395)
    ax2.set_xlabel("Median DuckDB query latency (ms)")
    ax2.set_title("Partition Pruning vs Small-File Penalty", fontsize=11.5, color=INK, pad=10, loc="left")
    for bar, val in zip(bars2, layout_vals):
        ax2.text(val + 6, bar.get_y() + bar.get_height() / 2, f"{val:.1f} ms", va="center", ha="left", fontsize=8.6, fontweight="bold", color=INK)

    fig.text(
        0.065, 0.085,
        f"Pipeline refresh: Full 33-partition run = {pr['full_33_partition_seconds']:.1f}s (dev SLA 60s exceeded; prod SLA 300s met)  ·  "
        f"Incremental 1-day backfill = {pr['incremental_1_day_seconds']:.2f}s ({pr['speedup_x']:.1f}× faster)",
        fontsize=8.6, color=INK,
        bbox=dict(boxstyle="round,pad=0.35", fc=PANEL, ec=BORDER, lw=0.8),
    )

    add_source(fig, f"Local single-node benchmark ({b['environment']['os']}, Python {b['environment']['python']}, DuckDB {b['environment']['duckdb']}).")
    fig.savefig(IMG_BENCH, dpi=DPI)
    plt.close(fig)


def build_fault_and_cost_chart(metrics: dict[str, Any]) -> None:
    fi = metrics["fault_injection_suite"]
    proj = metrics["benchmarks"]["modeled_cloud_12m_projection"]
    scenarios = proj["scenarios"]

    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    style_figure(fig)
    add_header(
        fig,
        "All 7 Fault Scenarios Caught; Modeled Cloud Scan Drops 99%",
        "Left: Automated deterministic recovery proof (real local tests)  ·  Right: Modeled 12-month cloud cost at public list rates (not a billed invoice)",
    )

    # Left: Fault-injection matrix drawn cleanly as styled rows
    ax1 = fig.add_axes([0.05, 0.14, 0.49, 0.67])
    ax1.set_xlim(0, 1)
    ax1.set_ylim(-0.48, len(fi) + 1.05)
    ax1.axis("off")
    ax1.text(0.0, len(fi) + 0.55, "Automated Fault-Injection & Recovery Matrix", fontsize=11.5, fontweight="bold", color=INK, va="center")
    ax1.text(0.0, len(fi) + 0.08, "Scenario", fontsize=8.1, fontweight="bold", color=MUTED, va="center")
    ax1.text(0.55, len(fi) + 0.08, "Observed Result", fontsize=8.1, fontweight="bold", color=MUTED, va="center")
    ax1.text(0.87, len(fi) + 0.08, "Status", fontsize=8.1, fontweight="bold", color=MUTED, va="center", ha="center")

    for i, item in enumerate(fi):
        y = len(fi) - 0.85 - i
        bg = PAPER if i % 2 == 0 else PANEL
        row_box = FancyBboxPatch((0.0, y - 0.34), 0.99, 0.72, boxstyle="round,pad=0.005,rounding_size=0.03", facecolor=bg, edgecolor=BORDER, linewidth=0.7)
        ax1.add_patch(row_box)
        ax1.text(0.02, y + 0.02, f"{item['id']}  {item['scenario']}", fontsize=8.0, fontweight="bold", color=INK, va="center")
        ax1.text(0.55, y + 0.02, f"{item['observed']}\n({item['latency_ms']:.0f} ms)", fontsize=7.5, color=MUTED, va="center", linespacing=1.2)
        badge_color = SECONDARY if item["passed"] else HIGHLIGHT
        badge_text = "PASS" if item["passed"] else "FAIL"
        bpatch = FancyBboxPatch((0.82, y - 0.16), 0.12, 0.36, boxstyle="round,pad=0.005,rounding_size=0.06", facecolor=badge_color, edgecolor="none")
        ax1.add_patch(bpatch)
        ax1.text(0.88, y + 0.02, badge_text, fontsize=7.6, fontweight="bold", color="white", ha="center", va="center")

    # Right: Modeled 12-month cloud cost comparison
    ax2 = fig.add_axes([0.61, 0.21, 0.35, 0.56])
    style_axis(ax2, grid_axis="y")
    x = np.arange(len(scenarios))
    w = 0.35
    csv_totals = [s["csv_unpartitioned_total_usd"] for s in scenarios]
    zstd_totals = [s["zstd_partitioned_total_usd"] for s in scenarios]

    b_csv = ax2.bar(x - w / 2, csv_totals, w, color=HIGHLIGHT, label="Unpartitioned CSV (full scan)", zorder=3)
    b_zstd = ax2.bar(x + w / 2, zstd_totals, w, color=SECONDARY, label="Partitioned ZSTD Parquet (pruned)", zorder=3)
    ax2.set_xticks(x)
    ax2.set_xticklabels([s["label"].replace(" (", "\n(") for s in scenarios], fontsize=8.6)
    ax2.set_ylim(0, 152)
    ax2.set_ylabel("Modeled 12-month cost (USD)")
    ax2.set_title("Modeled 12-Mo Storage + Scan Cost*", fontsize=11.5, color=INK, pad=10, loc="left")
    ax2.legend(frameon=False, fontsize=8.3, loc="upper left")

    for bar, v in zip(b_csv, csv_totals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 3, f"${v:.0f}", ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=HIGHLIGHT)
    for bar, v in zip(b_zstd, zstd_totals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 3, f"${v:.2f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=SECONDARY)

    fig.text(
        0.61, 0.08,
        "*Modeled assumption: S3 Standard $0.023/GB-mo + serverless SQL $5/TB\n  scanned × 20 daily-slice queries/day (7,300/yr). Not an actual bill.",
        fontsize=7.6, color=MUTED, linespacing=1.35, parse_math=False,
    )

    add_source(fig, "Fault matrix verified locally via analyze.py + pytest; cloud costs modeled from measured local byte ratios.")
    fig.savefig(IMG_FAULT, dpi=DPI)
    plt.close(fig)


def write_manifest(metrics: dict[str, Any]) -> None:
    artifacts = [
        "/images/nyc-mobility-architecture.png",
        "/images/nyc-mobility-dq-reconciliation.png",
        "/images/nyc-mobility-benchmarks.png",
        "/images/nyc-mobility-fault-matrix.png",
    ]
    hashes = {a: _sha256(REPO_ROOT / "public" / a.lstrip("/")) for a in artifacts}
    manifest = {
        "schemaVersion": 2,
        "caseId": "nyc-mobility-lakehouse",
        "status": "verified",
        "source": {
            "name": "NYC TLC Yellow Taxi Trip Records (January 2025) & Taxi Zone Lookup",
            "url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
            "files": [metrics["source"]["taxi_file"], metrics["source"]["zones_file"]],
            "sha256": {
                metrics["source"]["taxi_file"]: metrics["source"]["taxi_sha256"],
                metrics["source"]["zones_file"]: metrics["source"]["zones_sha256"],
            },
            "rows": metrics["data_quality"]["bronze_rows"],
        },
        "validation": {
            "sqlCrossCheck": "projects/nyc-mobility-lakehouse/check.py (17 exact checks)",
            "checks": [c["name"] for c in metrics["dq_gate_results"] if c["passed"]],
            "faultInjectionPassed": sum(1 for r in metrics["fault_injection_suite"] if r["passed"]),
            "faultInjectionTotal": len(metrics["fault_injection_suite"]),
        },
        "artifacts": artifacts,
        "artifactHashes": hashes,
        "evidenceBoundary": (
            "All data quality counts, vendor reconciliation figures, CBD congestion fee totals, "
            "storage/compression measurements, small-file penalties, and 7 fault-injection proofs "
            "are measured locally on the real 3,475,226-row NYC TLC January 2025 dataset using "
            "DuckDB 1.5.4 and ZSTD Parquet. Cloud 12-month dollar estimates are explicitly labeled "
            "modeled projections from public list pricing, not production invoices."
        ),
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def main() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    build_architecture_diagram(metrics)
    build_dq_reconciliation_chart(metrics)
    build_benchmarks_chart(metrics)
    build_fault_and_cost_chart(metrics)
    write_manifest(metrics)
    print(f"Generated 4 PNG artifacts and schema-v2 manifest at {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
