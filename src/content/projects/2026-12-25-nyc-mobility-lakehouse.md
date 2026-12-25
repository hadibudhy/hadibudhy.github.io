---
title: "Building a reliable lakehouse for 3.5M taxi trips"
date: 2026-12-25
capabilities:
  - data-engineering
  - analytics-engineering
  - data-analytics
domains:
  - operations
  - public-policy
tags: ["Python", "DuckDB", "Parquet", "Data Engineering", "Lakehouse"]
excerpt: "A Medallion lakehouse prevents $1.84M in double-counted fees and speeds daily backfills 17.9×."
problem: "City mobility teams ingest millions of multi-vendor taxi trips each month. Naive scripts drop valid Flex-Fare revenue, double-count Vendor 1 surcharges, and scan full months for daily queries."
result: "The lakehouse keeps 100% row conservation and lifts Vendor 1 reconciliation to 99.99% ($1.84M overcount prevented). It shrinks disk 6.84×, speeds backfills 17.9×, and catches 7/7 faults."
decision: "Adopt daily Hive-partitioned ZSTD Parquet with DuckDB, split Flex-Fare contracts, vendor accounting normalization, and checkpointed DAG orchestration."
featured: true
published: true
caseId: nyc-mobility-lakehouse
kind: flagship
codePath: tree/master/projects/nyc-mobility-lakehouse
displayOrder: -7
evidenceManifest: /data/evidence/nyc-mobility-lakehouse.json
evidenceVisuals:
  - /images/nyc-mobility-architecture.png
  - /images/nyc-mobility-dq-reconciliation.png
  - /images/nyc-mobility-benchmarks.png
  - /images/nyc-mobility-fault-matrix.png
header:
  teaser: /images/nyc-mobility-architecture.png
---

## Executive summary

Mobility finance teams rely on trip records from multiple meter vendors to audit revenue and track new city fees. When vendor schemas disagree or batch jobs fail halfway, reports silently lose money or double-count surcharges. A production data platform must catch bad rows early, protect valid revenue, and recover cleanly from failures.

This case study designs, builds, and tests a nine-layer **Medallion lakehouse** (raw Bronze, cleaned Silver, and business-ready Gold layers). Across **3,475,226** real NYC Yellow Taxi trips from January 2025, it keeps **100%** row conservation and prevents **$1,837,256.00** in Vendor 1 double-counting. It also cuts disk footprint **6.84×** and runs single-day backfills **17.9×** faster than a full rebuild.

## Business problem and engineering challenges

Three real-world problems make this dataset harder than a standard ETL exercise. First, **Vendor 1 (CMT)** embeds the **$2.50** congestion surcharge and **$0.75** central business district (CBD) fee inside `extra`. **Vendor 2 (Curb)** reports each column separately, so one summation formula breaks finance reconciliation.

Second, **Flex-Fare trips (`payment_type = 0`)** leave five metered-only columns blank (`passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge`, and `Airport_fee`). A naive script that drops null rows deletes **540,149** legitimate trips (**15.54%** of volume).

Third, NYC launched its **$0.75** CBD congestion pricing fee on **January 5, 2025**. Teams needed an audit trail for pre-launch charges, delayed uploads (`7,646` trips), and out-of-month boundary dates (`22` trips). They also needed isolation for corrupt clock or GPS rows (`265` trips).

### Requirements and scope boundary

| Requirement | Target | Scope note |
|---|---|---|
| Row conservation | Bronze = Silver + Quarantine | Measured on 3,475,226 real rows |
| Freshness SLA | Under 2 days lag (`prod`) | Automated contract gate |
| Full pipeline SLA | Under 300s (`prod`), 60s (`dev`) | Local single-node runtime measured |
| Backfill SLA | Under 10s for 1 day | Atomic partition replacement |
| Security hygiene | Secret redaction + path guard | Zero raw data committed |

This study measures all data quality counts, reconciliation totals, benchmarks, and fault tests locally on the January 2025 NYC TLC file. It labels twelve-month cloud dollar estimates as modeled projections rather than actual invoices.

## Architecture design and trade-offs

The platform separates storage, compute, and orchestration across nine layers. **ZSTD Parquet** stores data openly on disk. **DuckDB** runs vectorized SQL queries without a managed server, and a **Python DAG orchestrator** manages retries, checkpoints, and backfills.

![Nine-layer Medallion lakehouse diagram linking sources, ingestion, Bronze, Silver, Quarantine, Gold star schema, contracts, checkpoints, logs, and finance marts](/images/nyc-mobility-architecture.png)

Every major choice balances simplicity against scale. I rejected a managed cloud warehouse because local CI cannot easily reproduce credentialed accounts. I also rejected streaming (Kafka and Flink) because TLC publishes batch files and finance reconciles daily. Daily Hive partitions (`pickup_date=YYYY-MM-DD`) avoid both full-month scans and tiny micro-files.

## Data quality, vendor accounting, and the Jan 5 rollout

In the Silver layer, the pipeline keeps every valid trip and isolates only corrupt records. Instead of dropping Flex-Fare nulls, the contract splits nine strict core fields from five metered-only fields. Out of **3,475,226** Bronze rows, **3,474,961** enter clean Silver. The pipeline moves **265** corrupt rows to Quarantine (`124` negative durations, `121` >200-mile spikes, and `20` >24-hour trips) with zero silent loss.

A deterministic surrogate key (`trip_sk`) also solves a real collision trap. Seven standard columns collide once (`2025-01-22 21:56:45`), differing only in `passenger_count` and `trip_distance`. Adding both columns protects that real trip while collapsing exact duplicate replays.

![Two-panel chart showing Vendor 1 reconciliation rising from 8.97% to 99.99% and daily Jan 5 CBD fee collections](/images/nyc-mobility-dq-reconciliation.png)

Vendor accounting normalization produced the largest financial impact. Under a naive formula, **Vendor 1** matched `total_amount` on only **8.97%** of metered trips (`605,788` mismatches). Removing embedded surcharges from `extra` preserves raw Bronze values and raises accuracy to **99.99%** (**39** mismatches). That fix prevents **$1,837,256.00** in double-counted fees in one month.

The Gold CBD mart (`mart_cbd_congestion_reconciliation`) tracks **$1,679,956.50** in net January revenue across **2,246,495** charges and **6,553** reversals. It surfaced **401** pre-launch charges on **January 4** (`21:58–23:59`, **$300.75**). It also caught a reversal jump from **16–34/day** earlier in the month to **1,016–1,348/day** during **January 27–31**.

## Performance and cost optimization

Local DuckDB benchmarks on **3,475,226** rows confirm why file layout matters more than query tuning alone. **ZSTD Parquet** shrinks monthly disk size from **348.1 MB** (CSV) to **50.9 MB** (**6.84×** smaller). It also cuts full-scan latency from **731.7 ms** to **23.3 ms** (**31.3×** faster).

![Horizontal bar charts comparing CSV versus Parquet storage sizes and query latency across compacted 33 daily partitions, unpartitioned ZSTD, and 667 small micro-files](/images/nyc-mobility-benchmarks.png)

Partitioning by `pickup_date` lets single-day queries prune **96.45%** of monthly bytes (**1.85 MB** read vs **52.2 MB** total). Conversely, leaving **667** uncompacted micro-files slowed full-month scans **8.31×** (`323.3 ms` vs `38.9 ms`) and single-day queries **12.3×** (`225.1 ms` vs `18.3 ms`).

Pipeline profiling via structured JSONL logs exposed two real bottlenecks during development. Materializing each Silver partition once cut Silver transform time in half. Scoping Gold `fct_trips` writes to the requested date window dropped incremental single-day backfill to **3.88 seconds**, which is **17.9×** faster than the **69.46-second** full 33-partition rebuild.

## Testing, fault injection, and modeled scale

Data pipelines fail from bad upstream drops, transient disk errors, and mid-run crashes. An automated harness injects seven real faults in isolated temp directories and verifies deterministic recovery on every run.

![Seven-row automated fault-injection matrix showing all scenarios passing locally alongside modeled 12-month cloud storage and scan costs across 1× to 10× fleet scale](/images/nyc-mobility-fault-matrix.png)

Every injected fault behaved as designed. Dropping `fare_amount` halted Bronze ingestion before transform. Orphan zone ID `999` and negative trip durations moved cleanly to Quarantine while preserving valid rows. A simulated transient `OSError` recovered on attempt three via exponential backoff. A crash injected before Gold resumed cleanly from `run_ledger.json`, skipping Bronze and Silver. A synthetic rename of JFK Airport verified **SCD Type 2** effective dating on `dim_zone`.

To estimate cloud cost without a live invoice, the right panel applies public list prices (`$0.023/GB-month` storage, `$5/TB` scan, 20 queries/day). At **10×** growth (**34.8M trips/month**), modeled 12-month cost drops from **$127.28** (CSV) to **$1.54** (partitioned ZSTD Parquet).

## Recommendation

The Data Platform Lead should standardize daily multi-vendor ingestion on **compacted, date-partitioned ZSTD Parquet with DuckDB**, split data contracts, and checkpointed orchestration.

| Option | Verdict | Why |
|---|---|---|
| Single naive reload script | Reject | Drops 540,149 Flex-Fare trips and double-counts $1.84M of Vendor 1 fees |
| Managed cloud warehouse now | Defer | Adds recurring cost and credentials before monthly volume exceeds 50 GB |
| Partitioned Medallion lakehouse | **Adopt** | Preserves revenue, catches 7/7 faults, and migrates openly to Trino or Snowflake later |

**Rollout and guardrails:**
- **Owner:** Data Platform Engineering Lead and Finance Analytics Lead.
- **Step 1:** Run daily ingestion with a 7-day idempotent backfill window to capture delayed vehicle uploads.
- **Step 2:** Alert on quarantine share above **1.0%**, freshness lag above **2 days**, or daily reversal spikes like January 27–31.
- **Step 3:** Review `dim_zone` updates monthly via SCD Type 2 and escalate unexplained Vendor 1 firmware drift immediately.
- **Scale trigger:** Keep open Parquet contracts intact and swap DuckDB for Trino, Athena, or Snowflake at higher scale. Trigger that migration once monthly volume exceeds **50 GB** or analysts pass **20**.

## Limitations and takeaway

This local study covers one month (**January 2025**) of public yellow taxi records. It cannot prove live multi-user concurrency, IAM behavior, or cloud egress invoices. Two trade-offs remain open:

1. **Silver footprint inflation:** Storing `trip_sk` as a 64-character hex string inflated Silver to **197.5 MB** versus **52.2 MB** in Bronze. Replacing hex strings with a 16-byte binary hash or `UBIGINT` key will cut storage nearly **3×**.
2. **Dev SLA gap:** Full 33-partition rebuild finished in **69.46s**, which passed the **300s** production SLA but missed the strict **60s** dev target by **9.5s**.

**Key takeaway.** Reliable data engineering protects revenue accuracy and failure recovery first, using the simplest open architecture that passes automated proof.

## Technical notes

### Engineering hypothesis results

| ID | Hypothesis | Measured result | Status |
|---|---|---|---|
| H1 | Vendor 1 normalization lifts match rate above 99% | 8.97% naive → **99.99%** normalized ($1.84M prevented) | Supported |
| H2 | ZSTD shrinks disk ≥5× and daily partition prunes ≥90% | **6.84×** smaller vs CSV, **96.45%** bytes pruned | Supported |
| H3 | Micro-files slow full-month scan ≥2× vs 33 files | 667 files slowed scan **8.31×** (323.3 ms vs 38.9 ms) | Supported |
| H4 | 1-day backfill ≥5× faster and 7/7 faults caught | **17.9×** faster (3.88s vs 69.46s), **7/7** faults passed | Supported |

### Independent verification and artifacts

- **Independent SQL verification:** `projects/nyc-mobility-lakehouse/check.py` ran `check.sql` directly against immutable raw inputs and verified **17/17 exact metric matches**.
- **Automated tests:** `analytics/tests/test_nyc_mobility_lakehouse.py` runs **10** CI-safe synthetic/fault-injection tests plus **1** local SHA-256 and SQL verification test.
- **Reproducible source files:**
  - [Project Plan (`PLAN.md`)](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nyc-mobility-lakehouse/PLAN.md)
  - [Setup Guide (`README.md`)](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nyc-mobility-lakehouse/README.md)
  - [Engineering Decision Log (6 ADRs)](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nyc-mobility-lakehouse/docs/architecture-decisions.md)
  - [Data Quality Validation Report](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nyc-mobility-lakehouse/docs/data-quality-report.md)
  - [Operational Runbook](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nyc-mobility-lakehouse/docs/runbook.md)
  - [Published metrics JSON](/data/nyc-mobility-lakehouse-metrics.json)
  - [Evidence manifest JSON](/data/evidence/nyc-mobility-lakehouse.json)
