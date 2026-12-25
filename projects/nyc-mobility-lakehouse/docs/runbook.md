# Operational Runbook: NYC Mobility Lakehouse

This runbook covers day-2 operations, failure recovery, backfill procedures, data-contract triage, and security controls.

## 1. Environment & Configuration

| Variable | Purpose | Default |
|---|---|---|
| `LAKEHOUSE_ENV` | Preset (`dev`, `ci`, `prod`) controlling retry and SLA thresholds | `dev` |
| `LAKEHOUSE_ROOT` | Root directory for Bronze, Silver, Quarantine, Gold, and state files | `analysis_data/nyc_mobility_lakehouse` |
| `LAKEHOUSE_LOG_LEVEL` | Logging threshold | `INFO` |

All writes pass `ensure_within_root()` so misconfigured paths cannot escape `LAKEHOUSE_ROOT`. All structured log payloads pass `redact_secrets()` before writing to `state/pipeline_events.jsonl`.

## 2. Standard Execution

```powershell
# Full run (verifies raw SHA-256 and Bronze schema contract)
python projects/nyc-mobility-lakehouse/orchestrator.py --env prod --echo-logs

# Full rebuild + benchmarks + fault-injection proof + metrics JSON
python projects/nyc-mobility-lakehouse/analyze.py

# Independent DuckDB SQL verification against raw TLC files
python projects/nyc-mobility-lakehouse/check.py
```

## 3. Incident Response Playbooks

### 3.1 Mid-Pipeline Crash (Resume from Checkpoint)
1. Open `<LAKEHOUSE_ROOT>/state/run_ledger.json` and locate the failed `run_id` and `failed_stage`.
2. Inspect `<LAKEHOUSE_ROOT>/state/pipeline_events.jsonl` filtered by `run_id` for the root error.
3. Resolve the underlying issue (disk space, corrupt temp file, transient I/O).
4. Resume without repeating completed stages:
   ```powershell
   python projects/nyc-mobility-lakehouse/orchestrator.py --resume <run_id> --echo-logs
   ```
5. Confirm `status == "succeeded"` and `skipped_stages` lists the previously completed stages.

### 3.2 Late-Arriving Data or Vendor Restatements (Idempotent Backfill)
1. Identify the affected `pickup_date` window (for example, `2025-01-15` to `2025-01-17`).
2. Re-run only that window:
   ```powershell
   python projects/nyc-mobility-lakehouse/orchestrator.py --start-date 2025-01-15 --end-date 2025-01-17
   ```
3. Atomic `os.replace` swaps only those partitions; other days remain untouched.

### 3.3 Quarantine Rate Alert (> 1.0%)
1. Query `<LAKEHOUSE_ROOT>/quarantine/` grouped by `quarantine_reason` and `VendorID`.
2. Separate genuine upstream defects (clock resets, bad GPS distance) from schema/reference updates (new `LocationID` added to NYC taxi zones).
3. If a new `LocationID` appeared, update `nyc_taxi_zones.csv` (SCD Type 2 preserves history) and backfill the affected dates.

### 3.4 Upstream Schema Drift Failure
- **Missing required column / incompatible type:** Hard stop at `ingest_bronze`. Escalate to the upstream feed owner; never silently impute missing financial columns.
- **Additive new column:** Logged as `bronze_additive_schema_evolution` (info severity) and preserved in Bronze until Silver contracts are explicitly versioned.

### 3.5 Freshness or Pipeline SLA Breach
- Check `duration_ms` per stage in `state/pipeline_events.jsonl`.
- Verify partition file counts (`1` compacted file per `pickup_date` in Bronze/Silver/Gold) — if manual appends created micro-files, re-run compaction via `orchestrator.py` over the affected dates.

### 3.6 Secret Hygiene & Disaster Recovery
- **Secrets:** This platform reads local/public files with zero embedded keys. If deployed to cloud object storage, attach workload IAM roles (least privilege: read-only raw bucket, write-only lakehouse prefix) and rotate credentials via the cloud secret manager every 90 days.
- **Disaster recovery:** Raw files are immutable and SHA-256 pinned. Delete `silver/`, `quarantine/`, `gold/`, and re-run `orchestrator.py` to rebuild every mart deterministically from Bronze (or raw source).
