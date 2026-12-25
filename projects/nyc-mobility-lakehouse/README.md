# NYC Mobility Lakehouse Platform

This project implements a reproducible nine-layer Medallion lakehouse over 3,475,226 NYC Yellow Taxi trips from January 2025. It uses DuckDB, Hive-partitioned ZSTD Parquet, structured JSON logging, atomic checkpointed orchestration, and automated fault-injection tests.

## Architecture Summary

1. **Data Sources:** Raw NYC TLC Parquet (`56.42 MB`) and Taxi Zone CSV (`265` zones), pinned by SHA-256.
2. **Ingestion (`ingestion.py`):** Schema validation, retry with exponential backoff, watermark tracking, and atomic `.staging/` swaps.
3. **Bronze:** Immutable daily Hive partitions (`pickup_date=YYYY-MM-DD/part-000.parquet`).
4. **Silver and Quarantine (`transform.py`):** Deterministic `trip_sk`, Vendor 1 surcharge normalization, Flex-Fare contract split, and zero-loss quarantine routing.
5. **Gold Star Schema:** `dim_zone` (SCD Type 2), `dim_vendor`, `dim_payment_type`, `dim_date`, partitioned `fct_trips`, `mart_daily_zone_revenue`, and `mart_cbd_congestion_reconciliation`.
6. **Data Contracts (`contracts.py`):** Automated schema, null, FK, row-conservation, reconciliation, freshness, and volume anomaly checks.
7. **Orchestrator (`orchestrator.py`):** DAG runner with durable stage checkpoints (`run_ledger.json`) and date-window backfill.
8. **Observability (`logging_utils.py`, `config.py`):** JSONL event logs, secret redaction, root-path guards, and SLA tracking.
9. **Consumption:** Aggregate JSON metrics, independent SQL verification (`check.sql`), and four verified PNG artifacts.

## Key Measured Results

- **Row conservation:** `3,475,226` Bronze = `3,474,961` Silver + `265` Quarantine (`0` silent loss).
- **Vendor 1 accounting fix:** Match rate increased from `8.97%` to `99.99%`, preventing `$1,837,256.00` in surcharge double-counting.
- **Storage and pruning:** ZSTD Parquet is `6.84×` smaller than CSV (`50.9 MB` vs `348.1 MB`) and prunes `96.45%` of bytes for single-day queries.
- **Small-file penalty:** `667` micro-files slowed full-month scans `8.31×` (`323.3 ms` vs `38.9 ms`).
- **Incremental backfill:** Single-day refresh finished in `3.88s` versus `69.46s` for a full rebuild (`17.9×` faster).
- **Fault injection:** `7/7` automated scenarios passed deterministically.

## Reproducible Setup

Install the existing analytics dependencies:

```powershell
python -m pip install -r analytics/requirements.txt
```

Run the pipeline, SQL cross-check, tests, and chart publisher from the repository root:

```powershell
# Full run + benchmarks + fault-injection suite + metrics JSON
python projects/nyc-mobility-lakehouse/analyze.py

# Independent DuckDB SQL check against raw TLC files (17 checks)
python projects/nyc-mobility-lakehouse/check.py

# Incremental single-day backfill
python projects/nyc-mobility-lakehouse/orchestrator.py --start-date 2025-01-15 --end-date 2025-01-15

# Generate 4 PNG artifacts and schema-v2 evidence manifest
python projects/nyc-mobility-lakehouse/publish.py

# Run CI-safe unit, recovery, and fault-injection tests
python -m pytest analytics/tests/test_nyc_mobility_lakehouse.py -q
```

## Documentation

- [Project Plan](PLAN.md)
- [Engineering Decision Log (ADRs)](docs/architecture-decisions.md)
- [Data Quality Validation Report](docs/data-quality-report.md)
- [Operational Runbook](docs/runbook.md)
