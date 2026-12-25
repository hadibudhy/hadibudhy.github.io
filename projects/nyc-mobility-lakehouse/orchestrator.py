"""Manifest-driven DAG orchestrator with checkpoints, resume, backfill, and SLA tracking."""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from config import PlatformConfig, ensure_within_root, load_config
from contracts import validate_gold_reconciliation, validate_silver_contracts
from ingestion import ingest_bronze_partitions
from logging_utils import StructuredLogger
from transform import build_gold_layer, build_silver_partitions


def _load_ledger(ledger_path: Path) -> dict[str, Any]:
    if ledger_path.exists():
        return json.loads(ledger_path.read_text(encoding="utf-8"))
    return {"runs": {}}


def _save_ledger(ledger_path: Path, lakehouse_root: Path, ledger: dict[str, Any]) -> None:
    ensure_within_root(ledger_path, lakehouse_root)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")


def run_pipeline(
    config: PlatformConfig,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    resume_run_id: str | None = None,
    inject_stage_failure: str | None = None,
    expected_latest_date: str | None = None,
    effective_date: str = "2025-01-01",
    verify_sha256: bool = True,
    echo_logs: bool = False,
) -> dict[str, Any]:
    """Execute Bronze -> Silver -> Gold -> DQ DAG with durable stage checkpoints."""
    config.ensure_dirs()
    ledger = _load_ledger(config.ledger_path)

    if resume_run_id:
        if resume_run_id not in ledger["runs"]:
            raise ValueError(f"Unknown resume_run_id: {resume_run_id}")
        run_id = resume_run_id
        run_state = ledger["runs"][run_id]
        completed = set(run_state["completed_stages"])
    else:
        run_id = f"run-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
        run_state = {
            "run_id": run_id,
            "env": config.env,
            "window": [start_date, end_date],
            "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": "running",
            "completed_stages": [],
            "skipped_stages": [],
            "stage_metrics": {},
            "dq_checks": [],
        }
        completed = set()
        ledger["runs"][run_id] = run_state

    logger = StructuredLogger(run_id, config.env, config.log_path, echo_stderr=echo_logs)
    t_start = time.perf_counter()
    con = duckdb.connect()
    try:
        stages = ["ingest_bronze", "build_silver", "build_gold", "run_dq_gates"]
        for stage in stages:
            if stage in completed:
                run_state["skipped_stages"].append(stage)
                logger.log(stage, "skipped_checkpoint")
                continue

            if inject_stage_failure == stage:
                run_state["status"] = "failed"
                run_state["failed_stage"] = stage
                _save_ledger(config.ledger_path, config.lakehouse_root, ledger)
                logger.log(stage, "injected_failure", level="ERROR")
                raise RuntimeError(f"Injected failure before stage: {stage}")

            if stage == "ingest_bronze":
                metrics = ingest_bronze_partitions(
                    con,
                    config.raw_parquet,
                    config.bronze_dir,
                    config.lakehouse_root,
                    config.watermark_path,
                    compression=config.parquet_compression,
                    start_date=start_date,
                    end_date=end_date,
                    expected_sha256=config.expected_taxi_sha256 if verify_sha256 else None,
                    retry_policy=config.retry,
                    logger=logger,
                    run_id=run_id,
                )
            elif stage == "build_silver":
                metrics = build_silver_partitions(
                    con,
                    config.bronze_dir,
                    config.silver_dir,
                    config.quarantine_dir,
                    config.raw_zones_csv,
                    config.lakehouse_root,
                    compression=config.parquet_compression,
                    start_date=start_date,
                    end_date=end_date,
                    cbd_launch_date=config.cbd_launch_date,
                    reporting_month_start=config.reporting_month_start,
                    reporting_month_end=config.reporting_month_end,
                    logger=logger,
                    run_id=run_id,
                )
            elif stage == "build_gold":
                metrics = build_gold_layer(
                    con,
                    config.silver_dir,
                    config.raw_zones_csv,
                    config.gold_dir,
                    config.lakehouse_root,
                    compression=config.parquet_compression,
                    start_date=start_date,
                    end_date=end_date,
                    effective_date=effective_date,
                    cbd_launch_date=config.cbd_launch_date,
                    logger=logger,
                    run_id=run_id,
                )
            else:
                t_dq = time.perf_counter()
                silver_checks = validate_silver_contracts(
                    con,
                    config.bronze_dir,
                    config.silver_dir,
                    config.quarantine_dir,
                    config.raw_zones_csv,
                    config.sla,
                )
                gold_checks = validate_gold_reconciliation(
                    con,
                    config.silver_dir,
                    config.gold_dir,
                    config.sla,
                    expected_latest_date=expected_latest_date,
                )
                all_checks = silver_checks + gold_checks
                run_state["dq_checks"] = [c.to_dict() for c in all_checks]
                hard_failures = [c for c in all_checks if c.severity == "error" and not c.passed]
                metrics = {
                    "total_checks": len(all_checks),
                    "passed_checks": sum(1 for c in all_checks if c.passed),
                    "hard_failures": len(hard_failures),
                    "duration_ms": round((time.perf_counter() - t_dq) * 1000.0, 2),
                }
                logger.log(
                    "run_dq_gates",
                    "failed" if hard_failures else "completed",
                    duration_ms=metrics["duration_ms"],
                    level="ERROR" if hard_failures else "INFO",
                    details={"hard_failures": [c.name for c in hard_failures]},
                )
                if hard_failures:
                    run_state["status"] = "failed"
                    run_state["failed_stage"] = stage
                    run_state["stage_metrics"][stage] = metrics
                    _save_ledger(config.ledger_path, config.lakehouse_root, ledger)
                    raise ValueError(f"Data quality gate failed: {[c.name for c in hard_failures]}")

            run_state["stage_metrics"][stage] = metrics
            run_state["completed_stages"].append(stage)
            _save_ledger(config.ledger_path, config.lakehouse_root, ledger)

        total_seconds = time.perf_counter() - t_start
        run_state["total_seconds"] = round(total_seconds, 3)
        run_state["sla_met"] = total_seconds <= config.sla.max_pipeline_seconds
        run_state["status"] = "succeeded"
        run_state["finished_at_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _save_ledger(config.ledger_path, config.lakehouse_root, ledger)
        return run_state
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NYC Mobility Lakehouse DAG pipeline.")
    parser.add_argument("--env", choices=["dev", "ci", "prod"], default=None)
    parser.add_argument("--start-date", default=None, help="Inclusive YYYY-MM-DD backfill start.")
    parser.add_argument("--end-date", default=None, help="Inclusive YYYY-MM-DD backfill end.")
    parser.add_argument("--resume", default=None, help="Resume a previous failed run_id.")
    parser.add_argument("--no-sha-check", action="store_true")
    parser.add_argument("--echo-logs", action="store_true")
    args = parser.parse_args()

    cfg = load_config(env=args.env)
    result = run_pipeline(
        cfg,
        start_date=args.start_date,
        end_date=args.end_date,
        resume_run_id=args.resume,
        verify_sha256=not args.no_sha_check,
        echo_logs=args.echo_logs,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "dq_checks"}, indent=2))


if __name__ == "__main__":
    main()
