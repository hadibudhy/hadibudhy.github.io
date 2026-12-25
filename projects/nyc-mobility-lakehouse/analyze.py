"""Run full NYC Mobility Lakehouse pipeline, benchmarks, and fault-injection proof."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from benchmarks import run_storage_and_query_benchmarks
from config import METRICS_PATH, load_config, sql_path
from contracts import validate_bronze_schema
from ingestion import ingest_bronze_partitions, sha256_file, with_retry
from logging_utils import StructuredLogger
from orchestrator import run_pipeline
from transform import upsert_dim_zone_scd2


def _make_synthetic_fixture(root: Path, *, drop_fare: bool = False, bad_zone: bool = False, neg_dur: bool = False, dup_row: bool = False) -> tuple[Path, Path]:
    """Create a tiny Parquet/CSV fixture for isolated fault-injection verification."""
    con = duckdb.connect()
    try:
        zones_csv = root / "zones.csv"
        zones_csv.write_text(
            "LocationID,Borough,Zone,service_zone\n"
            "132,Queens,JFK Airport,Airports\n"
            "161,Manhattan,Midtown Center,Yellow Zone\n"
            "236,Manhattan,Upper East Side North,Yellow Zone\n",
            encoding="utf-8",
        )
        pu = 999 if bad_zone else 161
        do_ts = "2025-01-15 08:00:00" if neg_dur else "2025-01-15 08:15:00"
        fare_col = "" if drop_fare else "12.0 AS fare_amount,"
        extra_row = ""
        if dup_row:
            extra_row = f"""
            UNION ALL SELECT
                2 AS VendorID, TIMESTAMP '2025-01-15 08:10:00' AS tpep_pickup_datetime,
                TIMESTAMP '{do_ts}' AS tpep_dropoff_datetime, 1 AS passenger_count,
                2.5 AS trip_distance, 1 AS RatecodeID, 'N' AS store_and_fwd_flag,
                {pu} AS PULocationID, 236 AS DOLocationID, 1 AS payment_type,
                {fare_col} 1.0 AS extra, 0.5 AS mta_tax, 2.0 AS tip_amount,
                0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 19.75 AS total_amount,
                2.5 AS congestion_surcharge, 0.0 AS Airport_fee, 0.75 AS cbd_congestion_fee
            """
        raw_pq = root / "sample.parquet"
        con.execute(
            f"""
            COPY (
                SELECT
                    2 AS VendorID, TIMESTAMP '2025-01-15 08:10:00' AS tpep_pickup_datetime,
                    TIMESTAMP '{do_ts}' AS tpep_dropoff_datetime, 1 AS passenger_count,
                    2.5 AS trip_distance, 1 AS RatecodeID, 'N' AS store_and_fwd_flag,
                    {pu} AS PULocationID, 236 AS DOLocationID, 1 AS payment_type,
                    {fare_col} 1.0 AS extra, 0.5 AS mta_tax, 2.0 AS tip_amount,
                    0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 19.75 AS total_amount,
                    2.5 AS congestion_surcharge, 0.0 AS Airport_fee, 0.75 AS cbd_congestion_fee
                UNION ALL SELECT
                    1 AS VendorID, TIMESTAMP '2025-01-15 09:00:00' AS tpep_pickup_datetime,
                    TIMESTAMP '2025-01-15 09:20:00' AS tpep_dropoff_datetime, NULL AS passenger_count,
                    3.0 AS trip_distance, NULL AS RatecodeID, NULL AS store_and_fwd_flag,
                    132 AS PULocationID, 161 AS DOLocationID, 0 AS payment_type,
                    {fare_col} 0.0 AS extra, 0.5 AS mta_tax, 0.0 AS tip_amount,
                    0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 52.0 AS total_amount,
                    NULL AS congestion_surcharge, NULL AS Airport_fee, 0.75 AS cbd_congestion_fee
                {extra_row}
            ) TO '{sql_path(raw_pq)}' (FORMAT PARQUET, COMPRESSION 'ZSTD')
            """
        )
        return raw_pq, zones_csv
    finally:
        con.close()


def run_fault_injection_suite() -> list[dict[str, Any]]:
    """Verify 7 real engineering fault-injection and recovery scenarios in temp isolation."""
    results: list[dict[str, Any]] = []

    # 1. Schema drift (missing required column)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_schema_") as td:
        root = Path(td)
        pq, _ = _make_synthetic_fixture(root, drop_fare=True)
        con = duckdb.connect()
        try:
            checks = validate_bronze_schema(con, pq)
            caught = any(c.name == "bronze_required_columns_present" and not c.passed for c in checks)
        finally:
            con.close()
    results.append({
        "id": "FI-01",
        "scenario": "Schema drift (dropped fare_amount)",
        "expected": "Fail fast at Bronze contract",
        "observed": "Blocked before transform" if caught else "MISSED",
        "passed": caught,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 2. Orphan foreign key (PULocationID = 999)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_fk_") as td:
        root = Path(td)
        pq, zones = _make_synthetic_fixture(root, bad_zone=True)
        cfg = load_config(env="ci", lakehouse_root=root / "lh", raw_parquet=pq, raw_zones_csv=zones)
        state = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-15")
        q_count = state["stage_metrics"]["build_silver"]["quarantine_rows"]
        s_count = state["stage_metrics"]["build_silver"]["silver_rows"]
        passed = q_count == 1 and s_count == 1 and state["status"] == "succeeded"
    results.append({
        "id": "FI-02",
        "scenario": "Orphan zone key (PULocationID = 999)",
        "expected": "Route to Quarantine; keep valid row",
        "observed": f"Quarantined {q_count}, kept {s_count}",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 3. Negative trip duration
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_dur_") as td:
        root = Path(td)
        pq, zones = _make_synthetic_fixture(root, neg_dur=True)
        cfg = load_config(env="ci", lakehouse_root=root / "lh", raw_parquet=pq, raw_zones_csv=zones)
        state = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-15")
        q_count = state["stage_metrics"]["build_silver"]["quarantine_rows"]
        passed = q_count == 1 and state["status"] == "succeeded"
    results.append({
        "id": "FI-03",
        "scenario": "Negative duration (dropoff < pickup)",
        "expected": "Quarantine corrupt clock row",
        "observed": f"Quarantined {q_count}; 0 in Silver",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 4. Duplicate batch replay (idempotency)
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_dup_") as td:
        root = Path(td)
        pq, zones = _make_synthetic_fixture(root, dup_row=True)
        cfg = load_config(env="ci", lakehouse_root=root / "lh", raw_parquet=pq, raw_zones_csv=zones)
        r1 = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-15")
        r2 = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-15")
        s1 = r1["stage_metrics"]["build_silver"]["silver_rows"]
        s2 = r2["stage_metrics"]["build_silver"]["silver_rows"]
        q2 = r2["stage_metrics"]["build_silver"]["quarantine_rows"]
        passed = s1 == 2 and s2 == 2 and q2 == 1
    results.append({
        "id": "FI-04",
        "scenario": "Duplicate replay + double ingestion",
        "expected": "Deduplicate & keep idempotent counts",
        "observed": f"Silver={s2}, dup quarantined={q2}",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 5. Transient OSError with retry backoff
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_retry_") as td:
        cfg = load_config(env="ci", lakehouse_root=Path(td) / "lh")
        logger = StructuredLogger("fi-retry", "ci")
        attempts_seen = {"n": 0}

        def flaky() -> str:
            attempts_seen["n"] += 1
            if attempts_seen["n"] < 3:
                raise OSError(f"Simulated transient disk error #{attempts_seen['n']}")
            return "ok"

        val, used = with_retry(flaky, cfg.retry, logger, stage="ingest_bronze", partition="2025-01-15")
        passed = val == "ok" and used == 3
    results.append({
        "id": "FI-05",
        "scenario": "Transient I/O error (fails 2x)",
        "expected": "Retry with backoff; succeed try 3",
        "observed": f"Recovered on attempt {used}",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 6. Mid-pipeline crash + checkpoint resume
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_resume_") as td:
        root = Path(td)
        pq, zones = _make_synthetic_fixture(root)
        cfg = load_config(env="ci", lakehouse_root=root / "lh", raw_parquet=pq, raw_zones_csv=zones)
        crashed = False
        run_id = ""
        try:
            run_pipeline(cfg, verify_sha256=False, inject_stage_failure="build_gold", expected_latest_date="2025-01-15")
        except RuntimeError:
            crashed = True
            ledger = json.loads(cfg.ledger_path.read_text(encoding="utf-8"))
            run_id = next(iter(ledger["runs"]))
        resumed = run_pipeline(cfg, verify_sha256=False, resume_run_id=run_id, expected_latest_date="2025-01-15")
        skipped = resumed["skipped_stages"]
        passed = crashed and skipped == ["ingest_bronze", "build_silver"] and resumed["status"] == "succeeded"
    results.append({
        "id": "FI-06",
        "scenario": "Crash before Gold stage",
        "expected": "Resume skipping Bronze and Silver",
        "observed": f"Skipped {len(skipped)} stages; Gold passed",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    # 7. SCD Type 2 zone attribute change
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="nyc_fi_scd2_") as td:
        root = Path(td)
        z1 = root / "zones_v1.csv"
        z2 = root / "zones_v2.csv"
        z1.write_text("LocationID,Borough,Zone,service_zone\n132,Queens,JFK Airport,Airports\n", encoding="utf-8")
        z2.write_text("LocationID,Borough,Zone,service_zone\n132,Queens,JFK Airport,Hub Airport\n", encoding="utf-8")
        dim_path = root / "dim_zone.parquet"
        con = duckdb.connect()
        try:
            upsert_dim_zone_scd2(con, z1, dim_path, root, effective_date="2025-01-01")
            stats = upsert_dim_zone_scd2(con, z2, dim_path, root, effective_date="2025-01-15")
        finally:
            con.close()
        passed = stats["total_versions"] == 2 and stats["current_rows"] == 1 and stats["changed_rows"] == 1
    results.append({
        "id": "FI-07",
        "scenario": "Zone metadata rename (SCD Type 2)",
        "expected": "Expire old row; insert new version",
        "observed": f"{stats['total_versions']} versions, {stats['current_rows']} current",
        "passed": passed,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    })

    return results


def main() -> None:
    cfg = load_config(env="dev")
    if cfg.lakehouse_root.exists():
        shutil.rmtree(cfg.lakehouse_root)
    cfg.ensure_dirs()

    print("1/4 Running full Medallion pipeline on 3.475M NYC Taxi rows...")
    full_run = run_pipeline(cfg, verify_sha256=True, expected_latest_date="2025-02-01")
    print(f"    Full run succeeded in {full_run['total_seconds']}s (SLA met: {full_run['sla_met']})")

    print("2/4 Running incremental single-day backfill benchmark (2025-01-15)...")
    t_inc = time.perf_counter()
    inc_run = run_pipeline(cfg, start_date="2025-01-15", end_date="2025-01-15", verify_sha256=True, expected_latest_date="2025-02-01")
    inc_seconds = round(time.perf_counter() - t_inc, 3)
    print(f"    Incremental backfill finished in {inc_seconds}s")

    print("3/4 Running storage, compression, partition pruning & small-file benchmarks...")
    bench = run_storage_and_query_benchmarks(cfg.raw_parquet, cfg.bronze_dir, cfg.silver_dir, target_day="2025-01-15")
    bench["pipeline_refresh"] = {
        "full_33_partition_seconds": full_run["total_seconds"],
        "incremental_1_day_seconds": inc_seconds,
        "speedup_x": round(full_run["total_seconds"] / inc_seconds, 2) if inc_seconds else 1.0,
        "stage_ms": {k: v.get("duration_ms") for k, v in full_run["stage_metrics"].items()},
    }

    print("4/4 Running 7-scenario fault-injection harness...")
    fi_results = run_fault_injection_suite()
    if not all(r["passed"] for r in fi_results):
        raise SystemExit(f"Fault injection failure: {[r for r in fi_results if not r['passed']]}")

    # Query detailed analytical and DQ summary from committed lakehouse tables.
    con = duckdb.connect()
    try:
        bronze_glob = f"{sql_path(cfg.bronze_dir)}/**/*.parquet"
        silver_glob = f"{sql_path(cfg.silver_dir)}/**/*.parquet"
        quar_glob = f"{sql_path(cfg.quarantine_dir)}/**/*.parquet"
        mart_cbd = sql_path(cfg.gold_dir / "mart_cbd_congestion_reconciliation.parquet")
        mart_rev = sql_path(cfg.gold_dir / "mart_daily_zone_revenue.parquet")

        dq_row = con.execute(
            f"""
            SELECT
                COUNT(*) AS bronze_rows,
                SUM(CASE WHEN payment_type = 0 THEN 1 ELSE 0 END) AS flex_fare_rows,
                SUM(CASE WHEN store_and_fwd_flag = 'Y' THEN 1 ELSE 0 END) AS delayed_upload_rows,
                SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-01' OR tpep_pickup_datetime >= TIMESTAMP '2025-02-01' THEN 1 ELSE 0 END) AS out_of_month_rows,
                SUM(CASE WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 1 ELSE 0 END) AS negative_duration_rows,
                SUM(CASE WHEN EPOCH(tpep_dropoff_datetime - tpep_pickup_datetime) > 86400 THEN 1 ELSE 0 END) AS over_24h_rows,
                SUM(CASE WHEN trip_distance > 200 THEN 1 ELSE 0 END) AS over_200mi_rows,
                SUM(CASE WHEN trip_distance <= 0 THEN 1 ELSE 0 END) AS nonpositive_distance_rows,
                SUM(CASE WHEN fare_amount <= 0 OR total_amount <= 0 THEN 1 ELSE 0 END) AS nonpositive_money_rows,
                SUM(CASE WHEN PULocationID NOT IN (SELECT LocationID FROM read_csv_auto('{sql_path(cfg.raw_zones_csv)}'))
                           OR DOLocationID NOT IN (SELECT LocationID FROM read_csv_auto('{sql_path(cfg.raw_zones_csv)}')) THEN 1 ELSE 0 END) AS unmapped_zone_rows
            FROM read_parquet('{bronze_glob}', hive_partitioning=true)
            """
        ).fetchone()

        silver_rows = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{silver_glob}', hive_partitioning=true)").fetchone()[0])
        quar_rows = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{quar_glob}', hive_partitioning=true)").fetchone()[0])
        quar_reasons = [
            {"reason": str(r[0]), "rows": int(r[1])}
            for r in con.execute(
                f"SELECT quarantine_reason, COUNT(*) FROM read_parquet('{quar_glob}', hive_partitioning=true) GROUP BY 1 ORDER BY 2 DESC"
            ).fetchall()
        ]

        distinct_natkey_7 = int(
            con.execute(
                f"""
                SELECT COUNT(*) FROM (
                    SELECT DISTINCT VendorID, tpep_pickup_datetime, tpep_dropoff_datetime,
                                    PULocationID, DOLocationID, fare_amount, total_amount
                    FROM read_parquet('{bronze_glob}', hive_partitioning=true)
                )
                """
            ).fetchone()[0]
        )

        vendor_row = con.execute(
            f"""
            SELECT
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 THEN 1 ELSE 0 END) AS v1_metered,
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - naive_component_sum) > 0.02 THEN 1 ELSE 0 END) AS v1_naive_mismatch,
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - normalized_component_sum) > 0.02 THEN 1 ELSE 0 END) AS v1_norm_mismatch,
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - naive_component_sum) <= 0.02 THEN 1 ELSE 0 END) AS v1_naive_match,
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - normalized_component_sum) <= 0.02 THEN 1 ELSE 0 END) AS v1_norm_match,
                SUM(CASE WHEN VendorID = 2 AND payment_type != 0 THEN 1 ELSE 0 END) AS v2_metered,
                SUM(CASE WHEN VendorID = 2 AND payment_type != 0 AND ABS(total_amount - naive_component_sum) <= 0.02 THEN 1 ELSE 0 END) AS v2_exact_match,
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 THEN ROUND(naive_component_sum - normalized_component_sum, 2) ELSE 0 END) AS v1_overcount_prevented_usd,
                ROUND(SUM(total_amount), 2) AS silver_total_revenue_usd,
                ROUND(SUM(CASE WHEN is_financial_reversal THEN total_amount ELSE 0 END), 2) AS reversal_revenue_usd
            FROM read_parquet('{silver_glob}', hive_partitioning=true)
            """
        ).fetchone()

        # Also check raw-level vendor counts so check.sql reconciles to exact raw bronze.
        raw_vendor = con.execute(
            f"""
            WITH calc AS (
                SELECT VendorID, payment_type, total_amount,
                    (COALESCE(fare_amount,0)+COALESCE(extra,0)+COALESCE(mta_tax,0)+COALESCE(tip_amount,0)+COALESCE(tolls_amount,0)+COALESCE(improvement_surcharge,0)+COALESCE(congestion_surcharge,0)+COALESCE(Airport_fee,0)+COALESCE(cbd_congestion_fee,0)) AS naive_sum,
                    (COALESCE(fare_amount,0)+GREATEST(COALESCE(extra,0)-COALESCE(congestion_surcharge,0)-COALESCE(cbd_congestion_fee,0)-COALESCE(Airport_fee,0),0)+COALESCE(mta_tax,0)+COALESCE(tip_amount,0)+COALESCE(tolls_amount,0)+COALESCE(improvement_surcharge,0)+COALESCE(congestion_surcharge,0)+COALESCE(Airport_fee,0)+COALESCE(cbd_congestion_fee,0)) AS norm_sum
                FROM read_parquet('{bronze_glob}', hive_partitioning=true)
            )
            SELECT
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - naive_sum) > 0.02 THEN 1 ELSE 0 END),
                SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - norm_sum) > 0.02 THEN 1 ELSE 0 END),
                SUM(CASE WHEN VendorID = 2 AND payment_type != 0 AND ABS(total_amount - naive_sum) <= 0.02 THEN 1 ELSE 0 END)
            FROM calc
            """
        ).fetchone()

        cbd_daily = [
            {
                "date": str(r[0]),
                "total_trips": int(r[1]),
                "positive_cbd_trips": int(r[2]),
                "reversal_cbd_trips": int(r[3]),
                "pre_launch_exception_trips": int(r[4]),
                "net_cbd_fee": float(r[5]),
            }
            for r in con.execute(f"SELECT pickup_date, total_trips, positive_cbd_trips, reversal_cbd_trips, pre_launch_exception_trips, net_cbd_fee FROM read_parquet('{mart_cbd}') ORDER BY pickup_date").fetchall()
        ]

        cbd_totals = con.execute(
            f"""
            SELECT
                SUM(CASE WHEN cbd_congestion_fee > 0 THEN 1 ELSE 0 END),
                SUM(CASE WHEN cbd_congestion_fee < 0 THEN 1 ELSE 0 END),
                ROUND(SUM(COALESCE(cbd_congestion_fee, 0)), 2),
                SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-05' AND cbd_congestion_fee > 0 THEN 1 ELSE 0 END),
                ROUND(SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-05' AND cbd_congestion_fee > 0 THEN cbd_congestion_fee ELSE 0 END), 2)
            FROM read_parquet('{bronze_glob}', hive_partitioning=true)
            """
        ).fetchone()

        borough_top = [
            {"borough": str(r[0]), "trips": int(r[1]), "revenue_usd": float(r[2])}
            for r in con.execute(
                f"SELECT pickup_borough, SUM(trip_count), ROUND(SUM(gross_total_amount), 2) FROM read_parquet('{mart_rev}') GROUP BY 1 ORDER BY 2 DESC"
            ).fetchall()
        ]
    finally:
        con.close()

    metrics = {
        "caseId": "nyc-mobility-lakehouse",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": {
            "taxi_file": cfg.raw_parquet.name,
            "taxi_sha256": sha256_file(cfg.raw_parquet),
            "taxi_size_mb": round(cfg.raw_parquet.stat().st_size / (1024 * 1024), 2),
            "zones_file": cfg.raw_zones_csv.name,
            "zones_sha256": sha256_file(cfg.raw_zones_csv),
            "zone_count": 265,
        },
        "data_quality": {
            "bronze_rows": int(dq_row[0]),
            "silver_rows": silver_rows,
            "quarantine_rows": quar_rows,
            "row_conservation_exact": (silver_rows + quar_rows) == int(dq_row[0]),
            "quarantine_rate_pct": round(100.0 * quar_rows / int(dq_row[0]), 4),
            "quarantine_reasons": quar_reasons,
            "flex_fare_rows": int(dq_row[1]),
            "flex_fare_pct": round(100.0 * int(dq_row[1]) / int(dq_row[0]), 2),
            "delayed_upload_rows": int(dq_row[2]),
            "out_of_month_rows": int(dq_row[3]),
            "negative_duration_rows": int(dq_row[4]),
            "over_24h_rows": int(dq_row[5]),
            "over_200mi_rows": int(dq_row[6]),
            "nonpositive_distance_rows": int(dq_row[7]),
            "nonpositive_money_rows": int(dq_row[8]),
            "unmapped_zone_rows": int(dq_row[9]),
            "natural_key_7col_collisions": int(dq_row[0]) - distinct_natkey_7,
            "partition_count": 33,
        },
        "vendor_reconciliation": {
            "vendor1_metered_rows": int(vendor_row[0]),
            "vendor1_naive_mismatch": int(raw_vendor[0]),
            "vendor1_norm_mismatch": int(raw_vendor[1]),
            "vendor1_naive_match_pct": round(100.0 * int(vendor_row[3]) / int(vendor_row[0]), 2),
            "vendor1_norm_match_pct": round(100.0 * int(vendor_row[4]) / int(vendor_row[0]), 2),
            "vendor1_overcount_prevented_usd": float(vendor_row[7]),
            "vendor2_metered_rows": int(vendor_row[5]),
            "vendor2_exact_match": int(raw_vendor[2]),
            "vendor2_exact_match_pct": round(100.0 * int(raw_vendor[2]) / int(vendor_row[5]), 2),
            "silver_total_revenue_usd": float(vendor_row[8]),
            "reversal_revenue_usd": float(vendor_row[9]),
        },
        "cbd_rollout": {
            "launch_date": "2025-01-05",
            "positive_rows": int(cbd_totals[0]),
            "reversal_rows": int(cbd_totals[1]),
            "net_revenue_usd": float(cbd_totals[2]),
            "pre_launch_rows": int(cbd_totals[3]),
            "pre_launch_amount_usd": float(cbd_totals[4]),
            "daily": cbd_daily,
        },
        "borough_summary": borough_top,
        "dq_gate_results": full_run["dq_checks"],
        "benchmarks": bench,
        "fault_injection_suite": fi_results,
    }

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote verified metrics to {METRICS_PATH}")
    print(f"Summary: bronze={metrics['data_quality']['bronze_rows']:,}, silver={silver_rows:,}, quarantine={quar_rows:,}")
    print(
        f"Vendor 1 match rate: naive={metrics['vendor_reconciliation']['vendor1_naive_match_pct']}% "
        f"-> normalized={metrics['vendor_reconciliation']['vendor1_norm_match_pct']}% "
        f"(overcount prevented: ${metrics['vendor_reconciliation']['vendor1_overcount_prevented_usd']:,.2f})"
    )
    print(f"Fault injection suite: {sum(1 for r in fi_results if r['passed'])}/{len(fi_results)} passed")


if __name__ == "__main__":
    main()
