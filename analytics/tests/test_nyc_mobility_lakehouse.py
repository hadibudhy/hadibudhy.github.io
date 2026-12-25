"""CI-safe automated tests for the NYC Mobility Lakehouse platform."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_DIR = REPO_ROOT / "projects" / "nyc-mobility-lakehouse"
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from config import (  # noqa: E402
    MANIFEST_PATH,
    METRICS_PATH,
    RAW_TAXI_PARQUET,
    ensure_within_root,
    load_config,
    redact_secrets,
    sql_path,
)
from contracts import validate_bronze_schema  # noqa: E402
from ingestion import sha256_file, with_retry  # noqa: E402
from logging_utils import StructuredLogger  # noqa: E402
from orchestrator import run_pipeline  # noqa: E402
from transform import upsert_dim_zone_scd2  # noqa: E402


def _write_fixture(
    root: Path,
    *,
    drop_fare: bool = False,
    bad_zone: bool = False,
    neg_duration: bool = False,
    include_dup: bool = False,
    include_vendor1_embedded: bool = False,
) -> tuple[Path, Path]:
    zones_csv = root / "zones.csv"
    zones_csv.write_text(
        "LocationID,Borough,Zone,service_zone\n"
        "132,Queens,JFK Airport,Airports\n"
        "161,Manhattan,Midtown Center,Yellow Zone\n"
        "236,Manhattan,Upper East Side North,Yellow Zone\n",
        encoding="utf-8",
    )
    pu_id = 999 if bad_zone else 161
    dropoff_ts = "2025-01-15 08:00:00" if neg_duration else "2025-01-15 08:15:00"
    fare_expr = "" if drop_fare else "12.0 AS fare_amount,"

    rows_sql = [
        f"""
        SELECT
            2 AS VendorID, TIMESTAMP '2025-01-15 08:10:00' AS tpep_pickup_datetime,
            TIMESTAMP '{dropoff_ts}' AS tpep_dropoff_datetime, 1 AS passenger_count,
            2.5 AS trip_distance, 1 AS RatecodeID, 'N' AS store_and_fwd_flag,
            {pu_id} AS PULocationID, 236 AS DOLocationID, 1 AS payment_type,
            {fare_expr} 1.0 AS extra, 0.5 AS mta_tax, 2.0 AS tip_amount,
            0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 19.75 AS total_amount,
            2.5 AS congestion_surcharge, 0.0 AS Airport_fee, 0.75 AS cbd_congestion_fee
        """,
        f"""
        SELECT
            1 AS VendorID, TIMESTAMP '2025-01-16 09:00:00' AS tpep_pickup_datetime,
            TIMESTAMP '2025-01-16 09:20:00' AS tpep_dropoff_datetime, NULL AS passenger_count,
            3.0 AS trip_distance, NULL AS RatecodeID, NULL AS store_and_fwd_flag,
            132 AS PULocationID, 161 AS DOLocationID, 0 AS payment_type,
            {fare_expr} 0.0 AS extra, 0.5 AS mta_tax, 0.0 AS tip_amount,
            0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 52.0 AS total_amount,
            NULL AS congestion_surcharge, NULL AS Airport_fee, 0.75 AS cbd_congestion_fee
        """,
    ]
    if include_dup:
        rows_sql.append(rows_sql[0])
    if include_vendor1_embedded:
        # Vendor 1 embeds congestion ($2.50) + cbd ($0.75) inside extra ($3.25).
        rows_sql.append(
            f"""
            SELECT
                1 AS VendorID, TIMESTAMP '2025-01-15 10:00:00' AS tpep_pickup_datetime,
                TIMESTAMP '2025-01-15 10:12:00' AS tpep_dropoff_datetime, 1 AS passenger_count,
                1.8 AS trip_distance, 1 AS RatecodeID, 'N' AS store_and_fwd_flag,
                161 AS PULocationID, 236 AS DOLocationID, 1 AS payment_type,
                {fare_expr} 3.25 AS extra, 0.5 AS mta_tax, 2.0 AS tip_amount,
                0.0 AS tolls_amount, 1.0 AS improvement_surcharge, 18.75 AS total_amount,
                2.5 AS congestion_surcharge, 0.0 AS Airport_fee, 0.75 AS cbd_congestion_fee
            """
        )

    raw_pq = root / "trips.parquet"
    con = duckdb.connect()
    try:
        con.execute(
            f"COPY ({' UNION ALL '.join(rows_sql)}) TO '{sql_path(raw_pq)}' (FORMAT PARQUET, COMPRESSION 'ZSTD')"
        )
    finally:
        con.close()
    return raw_pq, zones_csv


def test_idempotent_bronze_and_silver_reingestion(tmp_path: Path) -> None:
    raw_pq, zones = _write_fixture(tmp_path, include_dup=True)
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh", raw_parquet=raw_pq, raw_zones_csv=zones)
    r1 = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-16")
    r2 = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-16")

    assert r1["status"] == "succeeded"
    assert r2["status"] == "succeeded"
    assert r1["stage_metrics"]["build_silver"]["silver_rows"] == 2
    assert r2["stage_metrics"]["build_silver"]["silver_rows"] == 2
    assert r2["stage_metrics"]["build_silver"]["quarantine_rows"] == 1


def test_incremental_single_day_backfill_preserves_other_partitions(tmp_path: Path) -> None:
    raw_pq, zones = _write_fixture(tmp_path)
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh", raw_parquet=raw_pq, raw_zones_csv=zones)
    run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-16")
    day16_file = cfg.silver_dir / "pickup_date=2025-01-16" / "part-000.parquet"
    mtime_before = day16_file.stat().st_mtime_ns

    inc = run_pipeline(cfg, start_date="2025-01-15", end_date="2025-01-15", verify_sha256=False, expected_latest_date="2025-01-16")
    assert inc["stage_metrics"]["ingest_bronze"]["partitions_written"] == 1
    assert day16_file.stat().st_mtime_ns == mtime_before


def test_retry_policy_recovers_from_transient_oserror(tmp_path: Path) -> None:
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh")
    logger = StructuredLogger("test-retry", "ci", cfg.log_path)
    state = {"calls": 0}

    def flaky_op() -> str:
        state["calls"] += 1
        if state["calls"] < 3:
            raise OSError("temporary I/O glitch")
        return "recovered"

    result, attempts = with_retry(flaky_op, cfg.retry, logger, stage="ingest_bronze", partition="2025-01-15")
    assert result == "recovered"
    assert attempts == 3
    assert sum(1 for e in logger.events if e["status"] == "retrying") == 2


def test_checkpoint_resume_recovers_after_mid_pipeline_failure(tmp_path: Path) -> None:
    raw_pq, zones = _write_fixture(tmp_path)
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh", raw_parquet=raw_pq, raw_zones_csv=zones)

    with pytest.raises(RuntimeError, match="Injected failure"):
        run_pipeline(cfg, verify_sha256=False, inject_stage_failure="build_gold", expected_latest_date="2025-01-16")

    ledger = json.loads(cfg.ledger_path.read_text(encoding="utf-8"))
    failed_run_id = next(iter(ledger["runs"]))
    resumed = run_pipeline(cfg, verify_sha256=False, resume_run_id=failed_run_id, expected_latest_date="2025-01-16")
    assert resumed["status"] == "succeeded"
    assert resumed["skipped_stages"] == ["ingest_bronze", "build_silver"]


def test_fault_injection_schema_drift_caught(tmp_path: Path) -> None:
    raw_pq, _ = _write_fixture(tmp_path, drop_fare=True)
    con = duckdb.connect()
    try:
        checks = validate_bronze_schema(con, raw_pq)
    finally:
        con.close()
    req = next(c for c in checks if c.name == "bronze_required_columns_present")
    assert req.passed is False
    assert "fare_amount" in req.observed


def test_fault_injection_quarantine_fk_and_negative_duration(tmp_path: Path) -> None:
    raw_pq, zones = _write_fixture(tmp_path, bad_zone=True, neg_duration=True)
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh", raw_parquet=raw_pq, raw_zones_csv=zones)
    state = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-16")
    assert state["status"] == "succeeded"
    assert state["stage_metrics"]["build_silver"]["quarantine_rows"] == 1
    assert state["stage_metrics"]["build_silver"]["silver_rows"] == 1
    checks = {c["name"]: c["passed"] for c in state["dq_checks"]}
    assert checks["silver_row_conservation"] is True
    assert checks["silver_zone_fk_integrity"] is True
    assert checks["silver_duration_non_negative"] is True


def test_vendor_accounting_normalization_and_flex_fare_preservation(tmp_path: Path) -> None:
    raw_pq, zones = _write_fixture(tmp_path, include_vendor1_embedded=True)
    cfg = load_config(env="ci", lakehouse_root=tmp_path / "lh", raw_parquet=raw_pq, raw_zones_csv=zones)
    state = run_pipeline(cfg, verify_sha256=False, expected_latest_date="2025-01-16")
    assert state["status"] == "succeeded"

    con = duckdb.connect()
    try:
        rows = con.execute(
            f"""
            SELECT VendorID, payment_type, vendor_accounting_mode,
                   naive_component_sum, normalized_component_sum,
                   component_reconciliation_diff, is_flex_fare
            FROM read_parquet('{sql_path(cfg.silver_dir)}/**/*.parquet', hive_partitioning=true)
            ORDER BY VendorID, payment_type
            """
        ).fetchall()
    finally:
        con.close()

    by_key = {(int(r[0]), int(r[1])): r for r in rows}
    assert by_key[(1, 0)][2] == "flex_summary"
    assert by_key[(1, 0)][6] is True
    assert by_key[(1, 1)][2] == "embedded_extra"
    assert float(by_key[(1, 1)][3]) == 22.0  # double-counted naive sum
    assert float(by_key[(1, 1)][4]) == 18.75  # normalized sum matches total_amount
    assert abs(float(by_key[(1, 1)][5])) <= 0.01
    assert by_key[(2, 1)][2] == "disjoint_additive"


def test_dim_zone_scd_type2_effective_dating(tmp_path: Path) -> None:
    v1 = tmp_path / "z1.csv"
    v2 = tmp_path / "z2.csv"
    v1.write_text("LocationID,Borough,Zone,service_zone\n132,Queens,JFK Airport,Airports\n", encoding="utf-8")
    v2.write_text("LocationID,Borough,Zone,service_zone\n132,Queens,JFK Airport,Hub Airport\n", encoding="utf-8")
    dim_pq = tmp_path / "dim_zone.parquet"

    con = duckdb.connect()
    try:
        s1 = upsert_dim_zone_scd2(con, v1, dim_pq, tmp_path, effective_date="2025-01-01")
        s2 = upsert_dim_zone_scd2(con, v2, dim_pq, tmp_path, effective_date="2025-01-15")
        rows = con.execute(
            f"SELECT service_zone, effective_from, effective_to, is_current FROM read_parquet('{sql_path(dim_pq)}') ORDER BY effective_from"
        ).fetchall()
    finally:
        con.close()

    assert s1 == {"total_versions": 1, "current_rows": 1, "changed_rows": 0}
    assert s2 == {"total_versions": 2, "current_rows": 1, "changed_rows": 1}
    assert rows[0][0] == "Airports" and str(rows[0][2]) == "2025-01-15" and rows[0][3] is False
    assert rows[1][0] == "Hub Airport" and rows[1][2] is None and rows[1][3] is True


def test_secret_redaction_and_path_containment(tmp_path: Path) -> None:
    cleaned = redact_secrets({"api_key": "abc", "note": "Bearer secret123456", "safe": 42})
    assert cleaned["api_key"] == "***REDACTED***"
    assert "***REDACTED***" in cleaned["note"]
    assert cleaned["safe"] == 42

    with pytest.raises(ValueError, match="outside lakehouse root"):
        ensure_within_root(tmp_path.parent / "escape.parquet", tmp_path)


def test_published_metrics_and_evidence_manifest_contract() -> None:
    if not METRICS_PATH.exists() or not MANIFEST_PATH.exists():
        pytest.skip("Published artifacts not generated yet.")
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert metrics["caseId"] == "nyc-mobility-lakehouse"
    assert metrics["data_quality"]["row_conservation_exact"] is True
    assert manifest["schemaVersion"] == 2
    assert manifest["caseId"] == "nyc-mobility-lakehouse"
    assert manifest["status"] == "verified"
    assert len(manifest["artifacts"]) == 4


def test_raw_dataset_cross_check_local() -> None:
    if not RAW_TAXI_PARQUET.is_file():
        pytest.skip("Raw NYC TLC parquet not present in CI.")
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert sha256_file(RAW_TAXI_PARQUET) == metrics["source"]["taxi_sha256"]
    proc = subprocess.run(
        [sys.executable, str(PROJECT_DIR / "check.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
