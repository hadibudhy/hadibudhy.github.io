"""Bronze ingestion with SHA-256 verification, retry backoff, and atomic partition writes."""

from __future__ import annotations

import hashlib
import json
import os
import random
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypeVar

import duckdb

from config import RetryPolicy, ensure_within_root, sql_path
from contracts import validate_bronze_schema
from logging_utils import StructuredLogger

T = TypeVar("T")
TRANSIENT_EXCEPTIONS = (OSError, IOError, duckdb.IOException)


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Stream-compute SHA-256 without loading large Parquet files into RAM."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def with_retry(
    fn: Callable[[], T],
    policy: RetryPolicy,
    logger: StructuredLogger | None = None,
    *,
    stage: str = "ingest_bronze",
    partition: str | None = None,
) -> tuple[T, int]:
    """Execute fn with exponential backoff and jitter on transient I/O errors."""
    last_exc: Exception | None = None
    for attempt in range(1, policy.max_attempts + 1):
        try:
            result = fn()
            return result, attempt
        except TRANSIENT_EXCEPTIONS as exc:
            last_exc = exc
            if attempt >= policy.max_attempts:
                if logger:
                    logger.log(
                        stage,
                        "retry_exhausted",
                        partition=partition,
                        level="ERROR",
                        details={"attempt": attempt, "error": str(exc)},
                    )
                raise
            delay = min(
                policy.base_delay_seconds * (policy.backoff_multiplier ** (attempt - 1)),
                policy.max_delay_seconds,
            )
            if policy.jitter_seconds > 0:
                delay += random.uniform(0.0, policy.jitter_seconds)
            if logger:
                logger.log(
                    stage,
                    "retrying",
                    partition=partition,
                    level="WARNING",
                    details={"attempt": attempt, "next_delay_s": round(delay, 3), "error": str(exc)},
                )
            time.sleep(delay)
    raise RuntimeError(f"Unexpected retry exit: {last_exc}")


def ingest_bronze_partitions(
    con: duckdb.DuckDBPyConnection,
    raw_parquet: Path,
    bronze_dir: Path,
    lakehouse_root: Path,
    watermark_path: Path,
    *,
    compression: str = "zstd",
    start_date: str | None = None,
    end_date: str | None = None,
    expected_sha256: str | None = None,
    retry_policy: RetryPolicy | None = None,
    logger: StructuredLogger | None = None,
    run_id: str = "manual",
) -> dict[str, object]:
    """Atomically extract Hive-partitioned Bronze ZSTD Parquet files by pickup_date."""
    t0 = time.perf_counter()
    policy = retry_policy or RetryPolicy()
    ensure_within_root(bronze_dir, lakehouse_root)
    bronze_dir.mkdir(parents=True, exist_ok=True)

    actual_sha = sha256_file(raw_parquet)
    if expected_sha256 and actual_sha != expected_sha256:
        raise ValueError(f"Source SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")

    schema_checks = validate_bronze_schema(con, raw_parquet)
    failed_schema = [c for c in schema_checks if c.severity == "error" and not c.passed]
    if failed_schema:
        details = "; ".join(c.message for c in failed_schema)
        if logger:
            logger.log("ingest_bronze", "schema_failed", level="ERROR", details={"errors": details})
        raise ValueError(f"Bronze schema contract failed: {details}")

    filters: list[str] = []
    if start_date:
        filters.append(f"CAST(tpep_pickup_datetime AS DATE) >= DATE '{start_date}'")
    if end_date:
        filters.append(f"CAST(tpep_pickup_datetime AS DATE) <= DATE '{end_date}'")
    where_sql = f"WHERE {' AND '.join(filters)}" if filters else ""

    date_rows = con.execute(
        f"""
        SELECT CAST(tpep_pickup_datetime AS DATE) AS d, COUNT(*) AS n
        FROM read_parquet('{sql_path(raw_parquet)}')
        {where_sql}
        GROUP BY 1
        ORDER BY 1
        """
    ).fetchall()

    staging_root = ensure_within_root(bronze_dir / ".staging" / run_id, lakehouse_root)
    if staging_root.exists():
        shutil.rmtree(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)

    partition_counts: dict[str, int] = {}
    attempts_total = 0
    try:
        for d_val, n_val in date_rows:
            d_str = str(d_val)
            stage_file = staging_root / f"pickup_date={d_str}.parquet"
            target_dir = ensure_within_root(bronze_dir / f"pickup_date={d_str}", lakehouse_root)
            target_file = target_dir / "part-000.parquet"

            def _write_one() -> None:
                con.execute(
                    f"""
                    COPY (
                        SELECT *
                        FROM read_parquet('{sql_path(raw_parquet)}')
                        WHERE CAST(tpep_pickup_datetime AS DATE) = DATE '{d_str}'
                    ) TO '{sql_path(stage_file)}'
                    (FORMAT PARQUET, COMPRESSION '{compression.upper()}', OVERWRITE_OR_IGNORE true)
                    """
                )
                target_dir.mkdir(parents=True, exist_ok=True)
                os.replace(stage_file, target_file)

            _, used_attempts = with_retry(_write_one, policy, logger, stage="ingest_bronze", partition=d_str)
            attempts_total += used_attempts
            partition_counts[d_str] = int(n_val)
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)
        staging_parent = bronze_dir / ".staging"
        if staging_parent.exists() and not any(staging_parent.iterdir()):
            staging_parent.rmdir()

    existing: dict[str, object] = {}
    if watermark_path.exists():
        existing = json.loads(watermark_path.read_text(encoding="utf-8"))
    merged_counts = dict(existing.get("partition_row_counts", {}))
    merged_counts.update(partition_counts)
    watermark = {
        "source_file": raw_parquet.name,
        "source_sha256": actual_sha,
        "last_ingested_date": max(merged_counts) if merged_counts else None,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "partition_count": len(merged_counts),
        "partition_row_counts": dict(sorted(merged_counts.items())),
    }
    ensure_within_root(watermark_path, lakehouse_root)
    watermark_path.parent.mkdir(parents=True, exist_ok=True)
    watermark_path.write_text(json.dumps(watermark, indent=2), encoding="utf-8")

    duration_ms = (time.perf_counter() - t0) * 1000.0
    total_rows = sum(partition_counts.values())
    if logger:
        logger.log(
            "ingest_bronze",
            "completed",
            row_count=total_rows,
            duration_ms=duration_ms,
            details={
                "partitions_written": len(partition_counts),
                "attempts_total": attempts_total,
                "window": [start_date, end_date],
                "source_sha256": actual_sha[:12],
            },
        )
    return {
        "source_sha256": actual_sha,
        "partitions_written": len(partition_counts),
        "rows_written": total_rows,
        "duration_ms": round(duration_ms, 2),
        "last_ingested_date": watermark["last_ingested_date"],
        "schema_checks": [c.to_dict() for c in schema_checks],
    }
