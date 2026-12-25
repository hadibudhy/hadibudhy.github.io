"""Reproducible local storage, compression, partition-pruning, and small-file benchmarks."""

from __future__ import annotations

import platform
import shutil
import statistics
import tempfile
import time
from pathlib import Path
from typing import Any

import duckdb

from config import sql_path


def _dir_bytes(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _time_query_ms(con: duckdb.DuckDBPyConnection, query: str, repeats: int = 3) -> float:
    con.execute(query).fetchall()  # warm-up
    samples: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        con.execute(query).fetchall()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return round(statistics.median(samples), 2)


def run_storage_and_query_benchmarks(
    raw_parquet: Path,
    bronze_dir: Path,
    silver_dir: Path,
    target_day: str = "2025-01-15",
) -> dict[str, Any]:
    """Measure real local DuckDB/Parquet performance on the full 3.475M-row dataset."""
    con = duckdb.connect()
    tmp_root = Path(tempfile.mkdtemp(prefix="nyc_lakehouse_bench_"))
    try:
        src = sql_path(raw_parquet)
        format_results: list[dict[str, Any]] = []

        # 1. Storage Format & Compression Benchmark (CSV vs Parquet Uncompressed/Snappy/ZSTD)
        specs = [
            ("CSV (uncompressed)", tmp_root / "full.csv", "FORMAT CSV, HEADER true", "read_csv_auto"),
            ("Parquet (uncompressed)", tmp_root / "full_uncomp.parquet", "FORMAT PARQUET, COMPRESSION 'UNCOMPRESSED'", "read_parquet"),
            ("Parquet (Snappy)", tmp_root / "full_snappy.parquet", "FORMAT PARQUET, COMPRESSION 'SNAPPY'", "read_parquet"),
            ("Parquet (ZSTD)", tmp_root / "full_zstd.parquet", "FORMAT PARQUET, COMPRESSION 'ZSTD'", "read_parquet"),
        ]
        csv_mb = 0.0
        for label, out_path, copy_opts, reader in specs:
            t0 = time.perf_counter()
            con.execute(f"COPY (SELECT * FROM read_parquet('{src}')) TO '{sql_path(out_path)}' ({copy_opts})")
            write_s = round(time.perf_counter() - t0, 2)
            size_mb = round(_dir_bytes(out_path) / (1024 * 1024), 2)
            if label.startswith("CSV"):
                csv_mb = size_mb
            q = (
                f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
                f"FROM {reader}('{sql_path(out_path)}') GROUP BY 1"
            )
            scan_ms = _time_query_ms(con, q, repeats=3)
            format_results.append(
                {
                    "format": label,
                    "size_mb": size_mb,
                    "compression_ratio_vs_csv": round(csv_mb / size_mb, 2) if size_mb else 1.0,
                    "write_seconds": write_s,
                    "full_scan_ms": scan_ms,
                }
            )

        # 2. Partition Pruning & Small-File Degradation Benchmark (single-day revenue query)
        unpart_path = tmp_root / "full_zstd.parquet"
        unpart_q = (
            f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
            f"FROM read_parquet('{sql_path(unpart_path)}') "
            f"WHERE CAST(tpep_pickup_datetime AS DATE) = DATE '{target_day}' GROUP BY 1"
        )
        unpart_ms = _time_query_ms(con, unpart_q, repeats=3)

        compacted_glob = f"{sql_path(bronze_dir)}/**/*.parquet"
        pruned_q = (
            f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
            f"FROM read_parquet('{compacted_glob}', hive_partitioning=true) "
            f"WHERE pickup_date = DATE '{target_day}' GROUP BY 1"
        )
        pruned_ms = _time_query_ms(con, pruned_q, repeats=3)

        # Create realistic small-file layout in one pass: 10 micro-files per day.
        small_root = tmp_root / "small_files"
        small_root.mkdir(parents=True, exist_ok=True)
        con.execute(
            f"""
            COPY (
                SELECT *,
                       CAST(tpep_pickup_datetime AS DATE) AS pickup_date,
                       CAST(hash(tpep_pickup_datetime, trip_distance, PULocationID, DOLocationID) % 10 AS INTEGER) AS _shard
                FROM read_parquet('{src}')
            ) TO '{sql_path(small_root)}'
            (FORMAT PARQUET, COMPRESSION 'ZSTD', PARTITION_BY (pickup_date, _shard))
            """
        )
        small_files_count = sum(1 for f in small_root.rglob("*.parquet") if f.is_file())

        small_glob = f"{sql_path(small_root)}/**/*.parquet"
        small_pruned_q = (
            f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
            f"FROM read_parquet('{small_glob}', hive_partitioning=true) "
            f"WHERE pickup_date = DATE '{target_day}' GROUP BY 1"
        )
        small_full_q = (
            f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
            f"FROM read_parquet('{small_glob}', hive_partitioning=true) GROUP BY 1"
        )
        small_pruned_ms = _time_query_ms(con, small_pruned_q, repeats=3)
        small_full_ms = _time_query_ms(con, small_full_q, repeats=3)
        compacted_full_q = (
            f"SELECT PULocationID, COUNT(*), ROUND(SUM(total_amount), 2) "
            f"FROM read_parquet('{compacted_glob}', hive_partitioning=true) GROUP BY 1"
        )
        compacted_full_ms = _time_query_ms(con, compacted_full_q, repeats=3)

        # 3. Byte-volume comparison (single day vs full month)
        day_bytes = _dir_bytes(bronze_dir / f"pickup_date={target_day}")
        month_bytes = _dir_bytes(bronze_dir)
        silver_month_bytes = _dir_bytes(silver_dir)
        prune_reduction_pct = round(100.0 * (1.0 - day_bytes / month_bytes), 2) if month_bytes else 0.0

        # 4. Modeled 12-Month Cloud Economics Projection (explicitly labeled modeled assumption!)
        # Public reference rates: S3 Standard $0.023/GB-mo, serverless scan $5.00/TB scanned,
        # 20 daily-slice dashboard queries/day across 365 days = 7,300 queries/year.
        zstd_mb = next(r["size_mb"] for r in format_results if r["format"] == "Parquet (ZSTD)")
        queries_per_year = 7300
        storage_rate_per_gb_mo = 0.023
        scan_rate_per_tb = 5.0
        modeled_scales: list[dict[str, Any]] = []
        for mult in (1, 5, 10):
            csv_month_gb = (csv_mb * mult) / 1024.0
            zstd_month_gb = (zstd_mb * mult) / 1024.0
            # Average cumulative GB-months over 12 months = 12 * 13 / 2 = 78 GB-month units per month of ingestion.
            gb_months_factor = 78.0
            csv_storage_usd = csv_month_gb * gb_months_factor * storage_rate_per_gb_mo
            zstd_storage_usd = zstd_month_gb * gb_months_factor * storage_rate_per_gb_mo
            # Unpartitioned CSV scans full trailing month; partitioned ZSTD scans 1 day (~1/31).
            csv_scan_tb = (csv_month_gb / 1024.0) * queries_per_year
            zstd_scan_tb = ((day_bytes * mult) / (1024.0 ** 4)) * queries_per_year
            csv_scan_usd = csv_scan_tb * scan_rate_per_tb
            zstd_scan_usd = zstd_scan_tb * scan_rate_per_tb
            modeled_scales.append(
                {
                    "scale_multiplier": mult,
                    "label": f"{mult}x ({round(3.475 * mult, 1)}M trips/mo)",
                    "csv_unpartitioned_storage_usd": round(csv_storage_usd, 2),
                    "csv_unpartitioned_scan_usd": round(csv_scan_usd, 2),
                    "csv_unpartitioned_total_usd": round(csv_storage_usd + csv_scan_usd, 2),
                    "zstd_partitioned_storage_usd": round(zstd_storage_usd, 2),
                    "zstd_partitioned_scan_usd": round(zstd_scan_usd, 2),
                    "zstd_partitioned_total_usd": round(zstd_storage_usd + zstd_scan_usd, 2),
                }
            )

        return {
            "environment": {
                "os": platform.platform(),
                "python": platform.python_version(),
                "duckdb": duckdb.__version__,
                "note": "Local single-node benchmark; median of 3 runs after 1 warm-up.",
            },
            "storage_formats": format_results,
            "query_layouts": {
                "target_day": target_day,
                "unpartitioned_zstd_single_day_ms": unpart_ms,
                "compacted_33_partitions_single_day_ms": pruned_ms,
                "small_330_files_single_day_ms": small_pruned_ms,
                "compacted_33_partitions_full_month_ms": compacted_full_ms,
                "small_330_files_full_month_ms": small_full_ms,
                "small_files_count": small_files_count,
                "single_day_bytes_mb": round(day_bytes / (1024 * 1024), 2),
                "bronze_month_bytes_mb": round(month_bytes / (1024 * 1024), 2),
                "silver_month_bytes_mb": round(silver_month_bytes / (1024 * 1024), 2),
                "bytes_pruned_pct": prune_reduction_pct,
                "small_file_full_scan_penalty_x": round(small_full_ms / compacted_full_ms, 2) if compacted_full_ms else 1.0,
            },
            "modeled_cloud_12m_projection": {
                "modeled_assumption": True,
                "assumptions": {
                    "storage_rate_usd_per_gb_month": storage_rate_per_gb_mo,
                    "scan_rate_usd_per_tb": scan_rate_per_tb,
                    "queries_per_year": queries_per_year,
                    "pricing_basis": "Public AWS S3 Standard & Athena-class serverless SQL list rates (not a billed invoice).",
                },
                "scenarios": modeled_scales,
            },
        }
    finally:
        con.close()
        shutil.rmtree(tmp_root, ignore_errors=True)
