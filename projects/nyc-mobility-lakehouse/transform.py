"""Silver cleaning, vendor accounting normalization, SCD Type 2 dim_zone, and Gold Star Schema."""

from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

import duckdb

from config import ensure_within_root, sql_path
from logging_utils import StructuredLogger

VENDOR_SEED = [
    (1, "CMT", "Creative Mobile Technologies", "embedded_extra"),
    (2, "Curb", "Curb Mobility (VeriFone)", "disjoint_additive"),
    (6, "Myle", "Myle Technologies", "flex_summary"),
    (7, "Helix", "Helix", "disjoint_additive"),
]

PAYMENT_SEED = [
    (0, "Flex Fare", False, True),
    (1, "Credit card", True, False),
    (2, "Cash", True, False),
    (3, "No charge", True, False),
    (4, "Dispute", True, False),
    (5, "Unknown", True, False),
    (6, "Voided trip", True, False),
]


def _write_atomic_parquet(
    con: duckdb.DuckDBPyConnection,
    select_sql: str,
    stage_file: Path,
    target_file: Path,
    lakehouse_root: Path,
    compression: str = "zstd",
) -> None:
    ensure_within_root(stage_file, lakehouse_root)
    ensure_within_root(target_file, lakehouse_root)
    stage_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.parent.mkdir(parents=True, exist_ok=True)
    con.execute(
        f"""
        COPY ({select_sql}) TO '{sql_path(stage_file)}'
        (FORMAT PARQUET, COMPRESSION '{compression.upper()}', OVERWRITE_OR_IGNORE true)
        """
    )
    os.replace(stage_file, target_file)


def build_silver_partitions(
    con: duckdb.DuckDBPyConnection,
    bronze_dir: Path,
    silver_dir: Path,
    quarantine_dir: Path,
    zone_csv_path: Path,
    lakehouse_root: Path,
    *,
    compression: str = "zstd",
    start_date: str | None = None,
    end_date: str | None = None,
    cbd_launch_date: str = "2025-01-05",
    reporting_month_start: str = "2025-01-01",
    reporting_month_end: str = "2025-01-31",
    logger: StructuredLogger | None = None,
    run_id: str = "manual",
) -> dict[str, object]:
    """Transform Bronze partitions into validated Silver and Quarantine with zero row loss."""
    t0 = time.perf_counter()
    ensure_within_root(silver_dir, lakehouse_root)
    ensure_within_root(quarantine_dir, lakehouse_root)
    silver_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    partition_dirs = sorted(p for p in bronze_dir.glob("pickup_date=*") if p.is_dir())
    if start_date:
        partition_dirs = [p for p in partition_dirs if p.name.split("=", 1)[1] >= start_date]
    if end_date:
        partition_dirs = [p for p in partition_dirs if p.name.split("=", 1)[1] <= end_date]

    staging_root = ensure_within_root(silver_dir / ".staging" / run_id, lakehouse_root)
    if staging_root.exists():
        shutil.rmtree(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)

    zone_sql = sql_path(zone_csv_path)
    silver_rows = 0
    quarantine_rows = 0

    try:
        for pdir in partition_dirs:
            d_str = pdir.name.split("=", 1)[1]
            src_glob = f"{sql_path(pdir)}/*.parquet"
            # Deterministic CTE classifying every row into clean Silver vs Quarantine.
            base_cte = f"""
            WITH valid_zones AS (
                SELECT DISTINCT LocationID FROM read_csv_auto('{zone_sql}')
            ),
            raw_rows AS (
                SELECT
                    VendorID,
                    tpep_pickup_datetime,
                    tpep_dropoff_datetime,
                    passenger_count,
                    trip_distance,
                    RatecodeID,
                    store_and_fwd_flag,
                    PULocationID,
                    DOLocationID,
                    payment_type,
                    fare_amount,
                    extra,
                    mta_tax,
                    tip_amount,
                    tolls_amount,
                    improvement_surcharge,
                    total_amount,
                    congestion_surcharge,
                    Airport_fee,
                    cbd_congestion_fee,
                    sha256(
                        CONCAT_WS('|',
                            COALESCE(CAST(VendorID AS VARCHAR), '<N>'),
                            COALESCE(CAST(tpep_pickup_datetime AS VARCHAR), '<N>'),
                            COALESCE(CAST(tpep_dropoff_datetime AS VARCHAR), '<N>'),
                            COALESCE(CAST(PULocationID AS VARCHAR), '<N>'),
                            COALESCE(CAST(DOLocationID AS VARCHAR), '<N>'),
                            COALESCE(CAST(trip_distance AS VARCHAR), '<N>'),
                            COALESCE(CAST(passenger_count AS VARCHAR), '<N>'),
                            COALESCE(CAST(payment_type AS VARCHAR), '<N>'),
                            COALESCE(CAST(fare_amount AS VARCHAR), '<N>'),
                            COALESCE(CAST(total_amount AS VARCHAR), '<N>')
                        )
                    ) AS trip_sk,
                    EPOCH(tpep_dropoff_datetime - tpep_pickup_datetime) AS trip_duration_seconds,
                    COALESCE(fare_amount, 0) + COALESCE(extra, 0) + COALESCE(mta_tax, 0)
                        + COALESCE(tip_amount, 0) + COALESCE(tolls_amount, 0)
                        + COALESCE(improvement_surcharge, 0) + COALESCE(congestion_surcharge, 0)
                        + COALESCE(Airport_fee, 0) + COALESCE(cbd_congestion_fee, 0) AS naive_component_sum
                FROM read_parquet('{src_glob}')
            ),
            deduped AS (
                SELECT
                    *,
                    ROW_NUMBER() OVER (PARTITION BY trip_sk ORDER BY tpep_pickup_datetime) AS _rn,
                    CASE
                        WHEN VendorID IS NULL OR tpep_pickup_datetime IS NULL OR tpep_dropoff_datetime IS NULL
                          OR PULocationID IS NULL OR DOLocationID IS NULL OR payment_type IS NULL
                          OR fare_amount IS NULL OR total_amount IS NULL OR trip_distance IS NULL
                            THEN 'missing_core_field'
                        WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 'negative_duration'
                        WHEN trip_duration_seconds > 86400 THEN 'duration_over_24h'
                        WHEN trip_distance > 200 THEN 'distance_over_200mi'
                        WHEN PULocationID NOT IN (SELECT LocationID FROM valid_zones)
                          OR DOLocationID NOT IN (SELECT LocationID FROM valid_zones)
                            THEN 'invalid_zone_id'
                        ELSE NULL
                    END AS _rule_reason
                FROM raw_rows
            ),
            classified AS (
                SELECT
                    trip_sk,
                    VendorID,
                    tpep_pickup_datetime,
                    tpep_dropoff_datetime,
                    CAST(trip_duration_seconds AS DOUBLE) AS trip_duration_seconds,
                    passenger_count,
                    trip_distance,
                    RatecodeID,
                    store_and_fwd_flag,
                    PULocationID,
                    DOLocationID,
                    payment_type,
                    fare_amount,
                    extra,
                    mta_tax,
                    tip_amount,
                    tolls_amount,
                    improvement_surcharge,
                    total_amount,
                    congestion_surcharge,
                    Airport_fee,
                    cbd_congestion_fee,
                    (payment_type = 0) AS is_flex_fare,
                    (store_and_fwd_flag = 'Y') AS is_delayed_upload,
                    (CAST(tpep_pickup_datetime AS DATE) < DATE '{reporting_month_start}'
                     OR CAST(tpep_pickup_datetime AS DATE) > DATE '{reporting_month_end}') AS is_out_of_month_boundary,
                    (fare_amount <= 0 OR total_amount <= 0) AS is_financial_reversal,
                    (CAST(tpep_pickup_datetime AS DATE) < DATE '{cbd_launch_date}'
                     AND COALESCE(cbd_congestion_fee, 0) > 0) AS is_pre_launch_cbd_fee,
                    CASE
                        WHEN payment_type = 0 THEN 'flex_summary'
                        WHEN VendorID = 1 THEN 'embedded_extra'
                        ELSE 'disjoint_additive'
                    END AS vendor_accounting_mode,
                    ROUND(naive_component_sum, 2) AS naive_component_sum,
                    ROUND(
                        CASE
                            WHEN VendorID = 1 AND payment_type != 0 THEN
                                COALESCE(fare_amount, 0)
                                + GREATEST(
                                    COALESCE(extra, 0)
                                    - COALESCE(congestion_surcharge, 0)
                                    - COALESCE(cbd_congestion_fee, 0)
                                    - COALESCE(Airport_fee, 0),
                                    0.0
                                )
                                + COALESCE(mta_tax, 0) + COALESCE(tip_amount, 0)
                                + COALESCE(tolls_amount, 0) + COALESCE(improvement_surcharge, 0)
                                + COALESCE(congestion_surcharge, 0) + COALESCE(Airport_fee, 0)
                                + COALESCE(cbd_congestion_fee, 0)
                            ELSE naive_component_sum
                        END,
                        2
                    ) AS normalized_component_sum,
                    ROUND(
                        total_amount - (
                            CASE
                                WHEN VendorID = 1 AND payment_type != 0 THEN
                                    COALESCE(fare_amount, 0)
                                    + GREATEST(
                                        COALESCE(extra, 0)
                                        - COALESCE(congestion_surcharge, 0)
                                        - COALESCE(cbd_congestion_fee, 0)
                                        - COALESCE(Airport_fee, 0),
                                        0.0
                                    )
                                    + COALESCE(mta_tax, 0) + COALESCE(tip_amount, 0)
                                    + COALESCE(tolls_amount, 0) + COALESCE(improvement_surcharge, 0)
                                    + COALESCE(congestion_surcharge, 0) + COALESCE(Airport_fee, 0)
                                    + COALESCE(cbd_congestion_fee, 0)
                                ELSE naive_component_sum
                            END
                        ),
                        2
                    ) AS component_reconciliation_diff,
                    COALESCE(_rule_reason, CASE WHEN _rn > 1 THEN 'exact_duplicate' ELSE NULL END) AS quarantine_reason
                FROM deduped
            )
            """

            # Materialize once per partition so sha256 + ROW_NUMBER run 1x instead of 3x.
            con.execute(f"CREATE OR REPLACE TEMP TABLE _classified_day AS {base_cte} SELECT * FROM classified")
            s_stage = staging_root / f"silver_{d_str}.parquet"
            s_target = silver_dir / f"pickup_date={d_str}" / "part-000.parquet"
            _write_atomic_parquet(
                con,
                "SELECT * EXCLUDE (quarantine_reason) FROM _classified_day WHERE quarantine_reason IS NULL",
                s_stage,
                s_target,
                lakehouse_root,
                compression,
            )

            s_count, q_count = (
                int(x)
                for x in con.execute(
                    """
                    SELECT
                        COALESCE(SUM(CASE WHEN quarantine_reason IS NULL THEN 1 ELSE 0 END), 0),
                        COALESCE(SUM(CASE WHEN quarantine_reason IS NOT NULL THEN 1 ELSE 0 END), 0)
                    FROM _classified_day
                    """
                ).fetchone()
            )
            silver_rows += s_count
            quarantine_rows += q_count

            q_target_dir = ensure_within_root(quarantine_dir / f"pickup_date={d_str}", lakehouse_root)
            if q_count > 0:
                q_stage = staging_root / f"quarantine_{d_str}.parquet"
                _write_atomic_parquet(
                    con,
                    "SELECT * FROM _classified_day WHERE quarantine_reason IS NOT NULL",
                    q_stage,
                    q_target_dir / "part-000.parquet",
                    lakehouse_root,
                    compression,
                )
            elif q_target_dir.exists():
                shutil.rmtree(q_target_dir)
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)
        staging_parent = silver_dir / ".staging"
        if staging_parent.exists() and not any(staging_parent.iterdir()):
            staging_parent.rmdir()

    duration_ms = (time.perf_counter() - t0) * 1000.0
    if logger:
        logger.log(
            "build_silver",
            "completed",
            row_count=silver_rows,
            duration_ms=duration_ms,
            details={
                "partitions_processed": len(partition_dirs),
                "quarantine_rows": quarantine_rows,
                "window": [start_date, end_date],
            },
        )
    return {
        "partitions_processed": len(partition_dirs),
        "silver_rows": silver_rows,
        "quarantine_rows": quarantine_rows,
        "duration_ms": round(duration_ms, 2),
    }


def upsert_dim_zone_scd2(
    con: duckdb.DuckDBPyConnection,
    zone_csv_path: Path,
    dim_zone_path: Path,
    lakehouse_root: Path,
    effective_date: str = "2025-01-01",
    compression: str = "zstd",
) -> dict[str, int]:
    """Maintain Slowly Changing Dimension Type 2 history for NYC taxi zones."""
    ensure_within_root(dim_zone_path, lakehouse_root)
    incoming = con.execute(
        f"""
        SELECT
            CAST(LocationID AS INTEGER) AS LocationID,
            COALESCE(Borough, 'Unknown') AS Borough,
            COALESCE(Zone, 'Unknown') AS Zone,
            COALESCE(service_zone, 'Unknown') AS service_zone,
            sha256(CONCAT_WS('|', COALESCE(Borough, ''), COALESCE(Zone, ''), COALESCE(service_zone, ''))) AS attr_hash
        FROM read_csv_auto('{sql_path(zone_csv_path)}')
        """
    ).df()

    stage_file = dim_zone_path.with_suffix(".staging.parquet")
    if not dim_zone_path.exists():
        con.register("_incoming_zones", incoming)
        try:
            _write_atomic_parquet(
                con,
                f"""
                SELECT
                    sha256(CONCAT_WS('|', CAST(LocationID AS VARCHAR), '{effective_date}', attr_hash)) AS zone_sk,
                    LocationID,
                    Borough,
                    Zone,
                    service_zone,
                    attr_hash,
                    DATE '{effective_date}' AS effective_from,
                    CAST(NULL AS DATE) AS effective_to,
                    TRUE AS is_current
                FROM _incoming_zones
                ORDER BY LocationID
                """,
                stage_file,
                dim_zone_path,
                lakehouse_root,
                compression,
            )
        finally:
            con.unregister("_incoming_zones")
        return {"total_versions": len(incoming), "current_rows": len(incoming), "changed_rows": 0}

    existing = con.execute(f"SELECT * FROM read_parquet('{sql_path(dim_zone_path)}')").df()
    current_map = existing[existing["is_current"]].set_index("LocationID")

    new_rows = []
    changed = 0
    for rec in incoming.itertuples(index=False):
        if rec.LocationID in current_map.index:
            prev = current_map.loc[rec.LocationID]
            if prev["attr_hash"] == rec.attr_hash:
                continue
            mask = (existing["LocationID"] == rec.LocationID) & (existing["is_current"])
            existing.loc[mask, "effective_to"] = effective_date
            existing.loc[mask, "is_current"] = False
            changed += 1
        new_rows.append(
            {
                "zone_sk": None,
                "LocationID": rec.LocationID,
                "Borough": rec.Borough,
                "Zone": rec.Zone,
                "service_zone": rec.service_zone,
                "attr_hash": rec.attr_hash,
                "effective_from": effective_date,
                "effective_to": None,
                "is_current": True,
            }
        )

    if new_rows:
        import pandas as pd

        existing["effective_from"] = existing["effective_from"].astype(str)
        existing["effective_to"] = existing["effective_to"].where(existing["effective_to"].notna(), None)
        merged = pd.concat([existing, pd.DataFrame(new_rows)], ignore_index=True)
        con.register("_merged_zones", merged)
        try:
            _write_atomic_parquet(
                con,
                """
                SELECT
                    COALESCE(zone_sk, sha256(CONCAT_WS('|', CAST(LocationID AS VARCHAR), CAST(effective_from AS VARCHAR), attr_hash))) AS zone_sk,
                    CAST(LocationID AS INTEGER) AS LocationID,
                    Borough,
                    Zone,
                    service_zone,
                    attr_hash,
                    CAST(effective_from AS DATE) AS effective_from,
                    CAST(effective_to AS DATE) AS effective_to,
                    CAST(is_current AS BOOLEAN) AS is_current
                FROM _merged_zones
                ORDER BY LocationID, effective_from
                """,
                stage_file,
                dim_zone_path,
                lakehouse_root,
                compression,
            )
        finally:
            con.unregister("_merged_zones")

    final_stats = con.execute(
        f"SELECT COUNT(*), SUM(CASE WHEN is_current THEN 1 ELSE 0 END) FROM read_parquet('{sql_path(dim_zone_path)}')"
    ).fetchone()
    return {
        "total_versions": int(final_stats[0]),
        "current_rows": int(final_stats[1]),
        "changed_rows": changed,
    }


def build_gold_layer(
    con: duckdb.DuckDBPyConnection,
    silver_dir: Path,
    zone_csv_path: Path,
    gold_dir: Path,
    lakehouse_root: Path,
    *,
    compression: str = "zstd",
    start_date: str | None = None,
    end_date: str | None = None,
    effective_date: str = "2025-01-01",
    cbd_launch_date: str = "2025-01-05",
    logger: StructuredLogger | None = None,
    run_id: str = "manual",
) -> dict[str, object]:
    """Build Gold Star Schema dimensions, partitioned fact table, and finance reconciliation marts."""
    t0 = time.perf_counter()
    ensure_within_root(gold_dir, lakehouse_root)
    gold_dir.mkdir(parents=True, exist_ok=True)
    fct_dir = gold_dir / "fct_trips"
    fct_dir.mkdir(parents=True, exist_ok=True)

    staging_root = ensure_within_root(gold_dir / ".staging" / run_id, lakehouse_root)
    if staging_root.exists():
        shutil.rmtree(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)

    try:
        dim_zone_path = gold_dir / "dim_zone.parquet"
        scd2_stats = upsert_dim_zone_scd2(con, zone_csv_path, dim_zone_path, lakehouse_root, effective_date, compression)

        vendor_values = ", ".join(f"({vid}, '{code}', '{name}', '{mode}')" for vid, code, name, mode in VENDOR_SEED)
        _write_atomic_parquet(
            con,
            f"SELECT * FROM (VALUES {vendor_values}) AS t(VendorID, vendor_code, vendor_name, accounting_mode)",
            staging_root / "dim_vendor.parquet",
            gold_dir / "dim_vendor.parquet",
            lakehouse_root,
            compression,
        )

        pay_values = ", ".join(
            f"({pid}, '{label}', {'TRUE' if m else 'FALSE'}, {'TRUE' if f else 'FALSE'})"
            for pid, label, m, f in PAYMENT_SEED
        )
        _write_atomic_parquet(
            con,
            f"SELECT * FROM (VALUES {pay_values}) AS t(payment_type, payment_label, expects_metered_fields, is_flex_fare)",
            staging_root / "dim_payment_type.parquet",
            gold_dir / "dim_payment_type.parquet",
            lakehouse_root,
            compression,
        )

        silver_glob = f"{sql_path(silver_dir)}/**/*.parquet"
        _write_atomic_parquet(
            con,
            f"""
            SELECT DISTINCT
                pickup_date,
                YEAR(pickup_date) AS year,
                MONTH(pickup_date) AS month,
                DAY(pickup_date) AS day,
                DAYNAME(pickup_date) AS day_name,
                (ISODOW(pickup_date) IN (6, 7)) AS is_weekend,
                (pickup_date >= DATE '{cbd_launch_date}') AS is_post_cbd_launch
            FROM read_parquet('{silver_glob}', hive_partitioning=true)
            ORDER BY pickup_date
            """,
            staging_root / "dim_date.parquet",
            gold_dir / "dim_date.parquet",
            lakehouse_root,
            compression,
        )

        partition_dirs = sorted(p for p in silver_dir.glob("pickup_date=*") if p.is_dir())
        if start_date:
            partition_dirs = [p for p in partition_dirs if p.name.split("=", 1)[1] >= start_date]
        if end_date:
            partition_dirs = [p for p in partition_dirs if p.name.split("=", 1)[1] <= end_date]
        fct_rows_written = 0
        for pdir in partition_dirs:
            d_str = pdir.name.split("=", 1)[1]
            s_glob = f"{sql_path(pdir)}/*.parquet"
            target = fct_dir / f"pickup_date={d_str}" / "part-000.parquet"
            _write_atomic_parquet(
                con,
                f"""
                SELECT
                    s.trip_sk,
                    s.VendorID,
                    s.tpep_pickup_datetime,
                    s.tpep_dropoff_datetime,
                    s.trip_duration_seconds,
                    s.passenger_count,
                    s.trip_distance,
                    s.RatecodeID,
                    s.PULocationID,
                    s.DOLocationID,
                    pz.zone_sk AS pu_zone_sk,
                    dz.zone_sk AS do_zone_sk,
                    s.payment_type,
                    s.fare_amount,
                    s.extra,
                    s.mta_tax,
                    s.tip_amount,
                    s.tolls_amount,
                    s.improvement_surcharge,
                    s.congestion_surcharge,
                    s.Airport_fee,
                    s.cbd_congestion_fee,
                    s.total_amount,
                    s.vendor_accounting_mode,
                    s.component_reconciliation_diff,
                    s.is_flex_fare,
                    s.is_delayed_upload,
                    s.is_out_of_month_boundary,
                    s.is_financial_reversal,
                    s.is_pre_launch_cbd_fee
                FROM read_parquet('{s_glob}') s
                LEFT JOIN read_parquet('{sql_path(dim_zone_path)}') pz
                  ON s.PULocationID = pz.LocationID AND pz.is_current = TRUE
                LEFT JOIN read_parquet('{sql_path(dim_zone_path)}') dz
                  ON s.DOLocationID = dz.LocationID AND dz.is_current = TRUE
                """,
                staging_root / f"fct_{d_str}.parquet",
                target,
                lakehouse_root,
                compression,
            )
            fct_rows_written += int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{sql_path(target)}')").fetchone()[0])

        fct_glob = f"{sql_path(fct_dir)}/**/*.parquet"
        fct_rows = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{fct_glob}', hive_partitioning=true)").fetchone()[0])
        _write_atomic_parquet(
            con,
            f"""
            SELECT
                f.pickup_date,
                z.Borough AS pickup_borough,
                z.Zone AS pickup_zone,
                f.PULocationID,
                COUNT(*) AS trip_count,
                ROUND(SUM(f.total_amount), 2) AS gross_total_amount,
                ROUND(SUM(CASE WHEN f.is_financial_reversal THEN 0 ELSE f.total_amount END), 2) AS positive_total_amount,
                ROUND(SUM(CASE WHEN f.is_financial_reversal THEN f.total_amount ELSE 0 END), 2) AS reversal_total_amount,
                SUM(CASE WHEN f.is_financial_reversal THEN 1 ELSE 0 END) AS reversal_trips,
                SUM(CASE WHEN f.is_flex_fare THEN 1 ELSE 0 END) AS flex_fare_trips,
                SUM(CASE WHEN f.is_delayed_upload THEN 1 ELSE 0 END) AS delayed_upload_trips
            FROM read_parquet('{fct_glob}', hive_partitioning=true) f
            LEFT JOIN read_parquet('{sql_path(dim_zone_path)}') z
              ON f.pu_zone_sk = z.zone_sk
            GROUP BY 1, 2, 3, 4
            ORDER BY 1, 2, 3
            """,
            staging_root / "mart_daily_zone_revenue.parquet",
            gold_dir / "mart_daily_zone_revenue.parquet",
            lakehouse_root,
            compression,
        )

        _write_atomic_parquet(
            con,
            f"""
            SELECT
                pickup_date,
                COUNT(*) AS total_trips,
                SUM(CASE WHEN cbd_congestion_fee > 0 THEN 1 ELSE 0 END) AS positive_cbd_trips,
                SUM(CASE WHEN cbd_congestion_fee < 0 THEN 1 ELSE 0 END) AS reversal_cbd_trips,
                SUM(CASE WHEN is_pre_launch_cbd_fee THEN 1 ELSE 0 END) AS pre_launch_exception_trips,
                ROUND(SUM(COALESCE(cbd_congestion_fee, 0)), 2) AS net_cbd_fee,
                ROUND(SUM(CASE WHEN is_pre_launch_cbd_fee THEN cbd_congestion_fee ELSE 0 END), 2) AS pre_launch_exception_amount
            FROM read_parquet('{fct_glob}', hive_partitioning=true)
            GROUP BY 1
            ORDER BY 1
            """,
            staging_root / "mart_cbd_congestion_reconciliation.parquet",
            gold_dir / "mart_cbd_congestion_reconciliation.parquet",
            lakehouse_root,
            compression,
        )
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)
        staging_parent = gold_dir / ".staging"
        if staging_parent.exists() and not any(staging_parent.iterdir()):
            staging_parent.rmdir()

    duration_ms = (time.perf_counter() - t0) * 1000.0
    if logger:
        logger.log(
            "build_gold",
            "completed",
            row_count=fct_rows,
            duration_ms=duration_ms,
            details={"dim_zone_scd2": scd2_stats},
        )
    return {
        "fct_trips_rows": fct_rows,
        "dim_zone_scd2": scd2_stats,
        "duration_ms": round(duration_ms, 2),
    }
