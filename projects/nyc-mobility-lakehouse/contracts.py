"""Declarative data contracts and quality validation gates."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

import duckdb

from config import SLAConfig, sql_path

EXPECTED_BRONZE_SCHEMA: dict[str, set[str]] = {
    "VendorID": {"INTEGER", "BIGINT", "SMALLINT", "TINYINT"},
    "tpep_pickup_datetime": {"TIMESTAMP", "TIMESTAMP_S", "TIMESTAMP_MS", "TIMESTAMP_NS"},
    "tpep_dropoff_datetime": {"TIMESTAMP", "TIMESTAMP_S", "TIMESTAMP_MS", "TIMESTAMP_NS"},
    "passenger_count": {"BIGINT", "INTEGER", "DOUBLE"},
    "trip_distance": {"DOUBLE", "FLOAT", "DECIMAL"},
    "RatecodeID": {"BIGINT", "INTEGER", "DOUBLE"},
    "store_and_fwd_flag": {"VARCHAR"},
    "PULocationID": {"INTEGER", "BIGINT"},
    "DOLocationID": {"INTEGER", "BIGINT"},
    "payment_type": {"BIGINT", "INTEGER"},
    "fare_amount": {"DOUBLE", "FLOAT", "DECIMAL"},
    "extra": {"DOUBLE", "FLOAT", "DECIMAL"},
    "mta_tax": {"DOUBLE", "FLOAT", "DECIMAL"},
    "tip_amount": {"DOUBLE", "FLOAT", "DECIMAL"},
    "tolls_amount": {"DOUBLE", "FLOAT", "DECIMAL"},
    "improvement_surcharge": {"DOUBLE", "FLOAT", "DECIMAL"},
    "total_amount": {"DOUBLE", "FLOAT", "DECIMAL"},
    "congestion_surcharge": {"DOUBLE", "FLOAT", "DECIMAL"},
    "Airport_fee": {"DOUBLE", "FLOAT", "DECIMAL"},
    "cbd_congestion_fee": {"DOUBLE", "FLOAT", "DECIMAL"},
}

CORE_NOT_NULL_COLUMNS = (
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "total_amount",
    "trip_distance",
)

METERED_ONLY_COLUMNS = (
    "passenger_count",
    "RatecodeID",
    "store_and_fwd_flag",
    "congestion_surcharge",
    "Airport_fee",
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    layer: str
    passed: bool
    severity: str
    observed: Any
    threshold: Any
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_type(duckdb_type: str) -> str:
    return duckdb_type.split("(", 1)[0].upper()


def validate_bronze_schema(con: duckdb.DuckDBPyConnection, parquet_path: Path) -> list[CheckResult]:
    """Validate required columns and types while allowing additive schema evolution."""
    rows = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{sql_path(parquet_path)}')").fetchall()
    actual = {str(r[0]): _normalize_type(str(r[1])) for r in rows}

    missing = sorted(set(EXPECTED_BRONZE_SCHEMA) - set(actual))
    extra = sorted(set(actual) - set(EXPECTED_BRONZE_SCHEMA))
    mismatched = {
        col: actual[col]
        for col, allowed in EXPECTED_BRONZE_SCHEMA.items()
        if col in actual and actual[col] not in allowed
    }

    checks = [
        CheckResult(
            name="bronze_required_columns_present",
            layer="bronze",
            passed=len(missing) == 0,
            severity="error",
            observed=missing,
            threshold=[],
            message="All 20 expected NYC TLC columns exist."
            if not missing
            else f"Missing required columns: {missing}",
        ),
        CheckResult(
            name="bronze_column_types_compatible",
            layer="bronze",
            passed=len(mismatched) == 0,
            severity="error",
            observed=mismatched,
            threshold={},
            message="All column types match the Bronze contract."
            if not mismatched
            else f"Incompatible column types: {mismatched}",
        ),
        CheckResult(
            name="bronze_additive_schema_evolution",
            layer="bronze",
            passed=True,
            severity="info" if extra else "info",
            observed=extra,
            threshold="allow_additive",
            message="No unexpected extra columns."
            if not extra
            else f"Additive columns detected and preserved: {extra}",
        ),
    ]
    return checks


def _parquet_glob(directory: Path) -> str:
    return f"{sql_path(directory)}/**/*.parquet"


def _has_parquet_files(directory: Path) -> bool:
    return directory.exists() and any(directory.rglob("*.parquet"))


def validate_silver_contracts(
    con: duckdb.DuckDBPyConnection,
    bronze_dir: Path,
    silver_dir: Path,
    quarantine_dir: Path,
    zone_csv_path: Path,
    sla: SLAConfig,
) -> list[CheckResult]:
    """Validate Silver invariants, FK integrity, Flex-Fare contract split, and row conservation."""
    bronze_glob = _parquet_glob(bronze_dir)
    silver_glob = _parquet_glob(silver_dir)
    bronze_count = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{bronze_glob}', hive_partitioning=true)").fetchone()[0])
    silver_count = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{silver_glob}', hive_partitioning=true)").fetchone()[0])
    quarantine_count = (
        int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{_parquet_glob(quarantine_dir)}', hive_partitioning=true)").fetchone()[0])
        if _has_parquet_files(quarantine_dir)
        else 0
    )

    core_null_expr = " + ".join(f"CASE WHEN {col} IS NULL THEN 1 ELSE 0 END" for col in CORE_NOT_NULL_COLUMNS)
    metered_null_expr = " + ".join(
        f"CASE WHEN payment_type != 0 AND {col} IS NULL THEN 1 ELSE 0 END" for col in METERED_ONLY_COLUMNS
    )

    stats = con.execute(
        f"""
        SELECT
          COALESCE(SUM({core_null_expr}), 0) AS core_nulls,
          COALESCE(SUM({metered_null_expr}), 0) AS metered_nulls,
          COALESCE(SUM(CASE WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 1 ELSE 0 END), 0) AS neg_dur,
          COALESCE(SUM(CASE WHEN trip_duration_seconds > 86400 THEN 1 ELSE 0 END), 0) AS over_24h,
          COALESCE(SUM(CASE WHEN trip_distance > 200 THEN 1 ELSE 0 END), 0) AS over_200mi,
          COALESCE(SUM(CASE WHEN PULocationID NOT IN (SELECT LocationID FROM read_csv_auto('{sql_path(zone_csv_path)}')) THEN 1 ELSE 0 END), 0) AS bad_pu,
          COALESCE(SUM(CASE WHEN DOLocationID NOT IN (SELECT LocationID FROM read_csv_auto('{sql_path(zone_csv_path)}')) THEN 1 ELSE 0 END), 0) AS bad_do,
          COUNT(*) - COUNT(DISTINCT trip_sk) AS dup_sk
        FROM read_parquet('{silver_glob}', hive_partitioning=true)
        """
    ).fetchone()

    core_nulls, metered_nulls, neg_dur, over_24h, over_200mi, bad_pu, bad_do, dup_sk = (int(x) for x in stats)
    quarantine_rate = quarantine_count / bronze_count if bronze_count else 0.0

    return [
        CheckResult(
            name="silver_row_conservation",
            layer="silver",
            passed=(silver_count + quarantine_count) == bronze_count,
            severity="error",
            observed=silver_count + quarantine_count,
            threshold=bronze_count,
            message="Bronze rows equal Silver plus Quarantine rows with zero silent loss."
            if (silver_count + quarantine_count) == bronze_count
            else f"Row conservation mismatch: {silver_count} + {quarantine_count} != {bronze_count}",
        ),
        CheckResult(
            name="silver_core_not_null",
            layer="silver",
            passed=core_nulls == 0,
            severity="error",
            observed=core_nulls,
            threshold=0,
            message="Zero nulls across all 9 strict core trip fields.",
        ),
        CheckResult(
            name="silver_metered_optional_contract",
            layer="silver",
            passed=metered_nulls == 0,
            severity="error",
            observed=metered_nulls,
            threshold=0,
            message="Zero unexpected nulls in metered-only fields for payment_type != 0.",
        ),
        CheckResult(
            name="silver_duration_non_negative",
            layer="silver",
            passed=(neg_dur + over_24h) == 0,
            severity="error",
            observed=neg_dur + over_24h,
            threshold=0,
            message="No negative-duration or >24h glitch trips in clean Silver.",
        ),
        CheckResult(
            name="silver_distance_bounds",
            layer="silver",
            passed=over_200mi == 0,
            severity="error",
            observed=over_200mi,
            threshold=0,
            message="No >200-mile meter spikes in clean Silver.",
        ),
        CheckResult(
            name="silver_zone_fk_integrity",
            layer="silver",
            passed=(bad_pu + bad_do) == 0,
            severity="error",
            observed=bad_pu + bad_do,
            threshold=0,
            message="100% of pickup and dropoff zones resolve in dim_zone.",
        ),
        CheckResult(
            name="silver_unique_trip_sk",
            layer="silver",
            passed=dup_sk == 0,
            severity="error",
            observed=dup_sk,
            threshold=0,
            message="Deterministic surrogate key trip_sk is unique across Silver.",
        ),
        CheckResult(
            name="silver_quarantine_rate_budget",
            layer="silver",
            passed=quarantine_rate <= sla.max_quarantine_rate,
            severity="warning",
            observed=round(quarantine_rate, 6),
            threshold=sla.max_quarantine_rate,
            message=f"Quarantine rate is {quarantine_rate:.4%} of Bronze rows.",
        ),
    ]


def validate_gold_reconciliation(
    con: duckdb.DuckDBPyConnection,
    silver_dir: Path,
    gold_dir: Path,
    sla: SLAConfig,
    expected_latest_date: str | None = None,
) -> list[CheckResult]:
    """Validate Gold star schema totals, CBD congestion reconciliation, freshness, and volume anomalies."""
    silver_count = int(
        con.execute(f"SELECT COUNT(*) FROM read_parquet('{_parquet_glob(silver_dir)}', hive_partitioning=true)").fetchone()[0]
    )
    fct_glob = _parquet_glob(gold_dir / "fct_trips")
    mart_rev = sql_path(gold_dir / "mart_daily_zone_revenue.parquet")
    mart_cbd = sql_path(gold_dir / "mart_cbd_congestion_reconciliation.parquet")

    fct_count, fct_total, fct_cbd, max_pickup_date = con.execute(
        f"""
        SELECT COUNT(*),
               COALESCE(ROUND(SUM(total_amount), 2), 0.0),
               COALESCE(ROUND(SUM(cbd_congestion_fee), 2), 0.0),
               CAST(MAX(pickup_date) AS VARCHAR)
        FROM read_parquet('{fct_glob}', hive_partitioning=true)
        """
    ).fetchone()
    mart_rev_total = float(con.execute(f"SELECT COALESCE(ROUND(SUM(gross_total_amount), 2), 0.0) FROM read_parquet('{mart_rev}')").fetchone()[0])
    mart_cbd_total = float(con.execute(f"SELECT COALESCE(ROUND(SUM(net_cbd_fee), 2), 0.0) FROM read_parquet('{mart_cbd}')").fetchone()[0])

    rev_diff = abs(float(fct_total) - mart_rev_total)
    cbd_diff = abs(float(fct_cbd) - mart_cbd_total)

    freshness_ok = True
    lag_days = 0
    if expected_latest_date and max_pickup_date:
        lag_days = (date.fromisoformat(expected_latest_date) - date.fromisoformat(max_pickup_date)).days
        freshness_ok = lag_days <= sla.max_freshness_lag_days

    daily_counts = [
        int(r[0])
        for r in con.execute(
            f"""
            SELECT COUNT(*) FROM read_parquet('{fct_glob}', hive_partitioning=true)
            WHERE is_out_of_month_boundary = FALSE
            GROUP BY pickup_date
            ORDER BY pickup_date
            """
        ).fetchall()
    ]
    anomaly_days = 0
    if len(daily_counts) >= 7:
        sorted_c = sorted(daily_counts)
        med = sorted_c[len(sorted_c) // 2]
        abs_dev = sorted(abs(x - med) for x in daily_counts)
        mad = abs_dev[len(abs_dev) // 2] or 1
        anomaly_days = sum(1 for x in daily_counts if 0.6745 * abs(x - med) / mad > sla.volume_z_threshold)

    return [
        CheckResult(
            name="gold_fct_matches_silver_count",
            layer="gold",
            passed=int(fct_count) == silver_count,
            severity="error",
            observed=int(fct_count),
            threshold=silver_count,
            message="Gold fct_trips row count exactly matches clean Silver.",
        ),
        CheckResult(
            name="gold_revenue_mart_reconciles",
            layer="gold",
            passed=rev_diff <= sla.reconciliation_tolerance_usd,
            severity="error",
            observed=round(rev_diff, 4),
            threshold=sla.reconciliation_tolerance_usd,
            message=f"mart_daily_zone_revenue reconciles to fct_trips within ${rev_diff:.2f}.",
        ),
        CheckResult(
            name="gold_cbd_mart_reconciles",
            layer="gold",
            passed=cbd_diff <= sla.reconciliation_tolerance_usd,
            severity="error",
            observed=round(cbd_diff, 4),
            threshold=sla.reconciliation_tolerance_usd,
            message=f"mart_cbd_congestion_reconciliation reconciles to fct_trips within ${cbd_diff:.2f}.",
        ),
        CheckResult(
            name="gold_freshness_sla",
            layer="gold",
            passed=freshness_ok,
            severity="error",
            observed=lag_days,
            threshold=sla.max_freshness_lag_days,
            message=f"Latest partition {max_pickup_date} has lag {lag_days} day(s).",
        ),
        CheckResult(
            name="gold_daily_volume_anomaly_monitor",
            layer="gold",
            passed=True,
            severity="info",
            observed=anomaly_days,
            threshold=sla.volume_z_threshold,
            message=f"Detected {anomaly_days} in-month day(s) beyond robust MAD z={sla.volume_z_threshold}.",
        ),
    ]
