# Engineering Decision Log (ADRs)

Each Architecture Decision Record documents the problem, viable alternatives, pros and cons, chosen design, accepted trade-offs, failure scenarios, and scaling triggers.

---

## ADR-01: DuckDB + Parquet Lakehouse vs Managed Cloud Warehouse

- **Problem:** Build a reproducible, auditable analytical lakehouse over 3.475 million monthly taxi trip records (59.16 MB ZSTD Parquet) with SQL analytics, Python orchestration, and zero vendor lock-in.
- **Alternatives:**
  1. Managed cloud warehouse (Snowflake / BigQuery) with dbt Cloud.
  2. Spark / PySpark cluster on Databricks or EMR.
  3. Embedded DuckDB compute over open Hive-partitioned ZSTD Parquet storage.
- **Comparison:**
  - *Managed warehouse:* Strong multi-user concurrency and RBAC, but introduces recurring credits, credentialed cloud setup, and poor local CI reproducibility.
  - *Spark cluster:* Scales past terabytes, but JVM boot overhead and cluster idle cost hurt single-node latency and simplicity at ~100 MB–10 GB/month.
  - *DuckDB + Parquet:* Zero external server cost, vectorized columnar execution, native Hive partition pruning, open file format portable to Trino/Snowflake/Spark later.
- **Selected Approach:** Embedded DuckDB + open Hive-partitioned ZSTD Parquet.
- **Trade-offs:** Limited concurrent BI writers and no built-in fine-grained IAM. Accepted because daily batch pipelines have one writer and open Parquet decouples storage from compute.
- **Failure Scenarios:** Local disk exhaustion or OOM on huge multi-year joins. Mitigated by per-day partition loops and DuckDB spilling.
- **Future Scalability:** Keep Parquet contracts intact; swap DuckDB for Trino, Athena, Snowflake external tables, or Spark once monthly volume passes ~50 GB or concurrent analysts exceed ~20.

---

## ADR-02: Daily Micro-Batch Partitioning vs Streaming (Kafka/Flink)

- **Problem:** Choose an ingestion cadence that satisfies finance reconciliation and daily zone operations while handling late-arriving `store_and_fwd_flag = 'Y'` uploads and out-of-month boundary events.
- **Alternatives:**
  1. Event-time streaming via Kafka + Flink.
  2. Unpartitioned monthly batch reload.
  3. Daily micro-batch partitioned by `pickup_date` with watermarked incremental backfill.
- **Selected Approach:** Daily micro-batch partitioned by `pickup_date`.
- **Trade-offs:** Latency is hours rather than seconds. Acceptable because TLC publishes monthly extracts and finance reconciliation runs T+1 daily.
- **Failure Scenarios:** Late vehicle uploads arriving days after pickup. Mitigated by re-running `--start-date / --end-date` idempotently over the trailing 3–7 day window.
- **Future Scalability:** Add Kafka/CDC upstream only if real-time surge pricing or dispatch SLA drops under 60 seconds.

---

## ADR-03: Compacted Daily Hive Partitions (`pickup_date`) vs Unpartitioned or Sub-Hourly Files

- **Problem:** Optimize both daily operational queries and full-month finance aggregations while avoiding the small-file metadata trap.
- **Alternatives:**
  1. Single unpartitioned ZSTD Parquet file.
  2. Sub-hourly or per-micro-batch files (330+ tiny files/month).
  3. Compacted daily Hive partitions (`pickup_date=YYYY-MM-DD/part-000.parquet`, 33 files/month).
- **Selected Approach:** Compacted daily Hive partitions in ZSTD Parquet.
- **Trade-offs:** Slightly slower single-day backfill planning than appending a tiny delta file, but dramatically cleaner reads and zero small-file accumulation.
- **Failure Scenarios:** High-cardinality partition keys (for example, `PULocationID` or hour) creating 8,000+ micro-files per month. Avoided by partitioning on `pickup_date` only.
- **Future Scalability:** Add monthly compaction into Iceberg/Delta tables when retaining multi-year history (>365 daily partitions).

---

## ADR-04: Quarantine Routing & Flex-Fare Contract Split vs Dropping Nulls

- **Problem:** 15.54% of trips (`payment_type = 0`, Flex-Fare) contain `NULL` in five metered-only columns (`passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge`, `Airport_fee`), while corrupt rows have negative durations or invalid zones.
- **Alternatives:**
  1. `dropna()` across all columns (silently discards 540,149 real paid trips).
  2. Keep everything unvalidated in Gold (breaks duration metrics and zone joins).
  3. Split strict core fields from metered-only optional fields; route corrupt rows to `quarantine/` with explicit `quarantine_reason`.
- **Selected Approach:** Contract split + zero-loss Quarantine routing (`bronze_rows == silver_rows + quarantine_rows`).
- **Trade-offs:** Analysts must check `is_flex_fare` when averaging passenger counts. Accepted because silent revenue deletion is far worse than an explicit flag.
- **Failure Scenarios:** Upstream vendor changes `payment_type` codes, masking genuine nulls. Mitigated by `silver_metered_optional_contract` and quarantine rate alert budget.
- **Future Scalability:** Route quarantined records to an operator replay queue with Slack/PagerDuty alerting when quarantine share exceeds 1%.

---

## ADR-05: Vendor-Specific Fare Accounting Normalization vs Uniform Formula

- **Problem:** Vendor 1 (CMT) embeds `congestion_surcharge` ($2.50) and `cbd_congestion_fee` ($0.75) inside `extra`, while Vendor 2 (Curb) reports disjoint additive columns. A single naive summation double-counts Vendor 1 surcharges.
- **Alternatives:**
  1. Ignore component reconciliation and trust `total_amount` blindly.
  2. Apply Vendor 2's additive formula uniformly (causes false finance discrepancies on Vendor 1).
  3. Tag `vendor_accounting_mode` per row (`embedded_extra`, `disjoint_additive`, `flex_summary`) and compute `normalized_component_sum` without overwriting raw Bronze values.
- **Selected Approach:** Explicit vendor accounting normalization in Silver while preserving raw columns untouched.
- **Trade-offs:** Slightly more transformation logic and vendor-specific rules to maintain when new vendors onboard.
- **Failure Scenarios:** Vendor 1 changes its meter firmware to emit disjoint `extra`. Detected immediately by `component_reconciliation_diff` drift monitoring.
- **Future Scalability:** Move vendor rules into a versioned YAML/JSON mapping table keyed by `(VendorID, effective_from)`.

---

## ADR-06: Atomic Staging Overwrite + Checkpoint Ledger + SCD Type 2 `dim_zone`

- **Problem:** Prevent partial/corrupt Parquet writes during mid-run crashes, avoid re-computing completed stages on retry, and preserve zone metadata history for audit reproducibility.
- **Alternatives:**
  1. Overwrite target Parquet files in place without staging.
  2. Re-run the entire pipeline from scratch on any failure.
  3. SCD Type 1 overwrite on `dim_zone`.
- **Selected Approach:** Stage to `.staging/<run_id>/` then `os.replace`, persist stage checkpoints in `run_ledger.json`, and maintain SCD Type 2 effective dates on `dim_zone`.
- **Trade-offs:** Temporary 2x disk usage for one partition during atomic swap, plus surrogate key joins (`pu_zone_sk`, `do_zone_sk`) in Gold.
- **Failure Scenarios:** Stale `.staging/` directories after `SIGKILL`. Cleaned automatically in `finally` blocks and safe to purge manually outside active runs.
- **Future Scalability:** Migrate `run_ledger.json` and `watermarks.json` to Postgres or Airflow/Dagster metadata DB when running multiple concurrent workers.
