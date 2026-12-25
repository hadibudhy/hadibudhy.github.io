# Project Plan: NYC Mobility Lakehouse Platform

## Stage 01: Business Understanding and Requirements

- **Decision owner:** Director of Data Platform Engineering and Finance Analytics Lead.
- **Business problem:** Monthly taxi extracts hold 3,475,226 trips across vendors. Naive scripts drop Flex-Fare revenue, double-count Vendor 1 surcharges, and scan full months for daily queries.
- **Goal:** Build an idempotent Medallion lakehouse that preserves valid revenue, quarantines corrupt trips, and audits the Jan 5, 2025 CBD fee.
- **Adaptive mode:** Diagnostic and engineering build.
- **Data license:** NYC TLC public trip record dataset (open public data, safe for portfolio publication).

### Functional Requirements
1. Ingest raw Parquet files with SHA-256 verification and strict Bronze schema checks.
2. Partition Bronze, Silver, and Gold fact tables by `pickup_date`.
3. Support incremental single-day and date-range backfill without touching unrelated partitions.
4. Separate strict core fields from metered-only optional fields so Flex-Fare rows stay intact.
5. Normalize Vendor 1 embedded surcharges without changing raw Bronze values.
6. Route corrupt records to Quarantine with explicit reasons and zero silent row loss.
7. Maintain Slowly Changing Dimension Type 2 history for `dim_zone`.
8. Run checkpointed DAG orchestration with automatic retry and resume.

### Non-Functional Requirements
- **Freshness SLA:** Daily partition lag under 2 days (`prod`).
- **Pipeline SLA:** Full monthly rebuild under 300 seconds (`prod`) and incremental daily backfill under 10 seconds.
- **Reliability:** Atomic staging writes (`os.replace`) and exponential backoff retry on transient I/O errors.
- **Security:** Redact secrets in structured logs, block writes outside `LAKEHOUSE_ROOT`, and commit zero raw data.
- **Cost target:** Keep cloud storage and daily scan costs under $2/month even at 10x fleet growth (modeled).

## Stage 02: Problem Structuring (MECE)

The platform failure modes split into four mutually exclusive branches:
1. **Ingestion and schema:** Missing columns, incompatible types, duplicate batch replays, and transient disk errors.
2. **Accounting and contracts:** Vendor 1 embedded surcharges, Flex-Fare metered nulls, and financial reversals.
3. **Physical layout:** Format bloat (CSV vs Parquet), small-file metadata overhead, and full-table scan cost.
4. **Operations and recovery:** Late-arriving uploads, mid-pipeline crashes, and zone reference updates.

## Stage 03: Falsifiable Engineering Hypotheses

- **H1 (Vendor normalization):** Vendor 1 naive reconciliation sits below 20% and normalization raises it above 99%, saving over $1M in false double-counting. Fail if normalized match stays below 95%.
- **H2 (Storage and pruning):** ZSTD Parquet shrinks disk footprint at least 5x versus CSV, and daily Hive partitioning prunes over 90% of single-day bytes. Fail if compression is under 3x.
- **H3 (Small-file penalty):** Hundreds of micro-files slow DuckDB full-month scans by at least 2x versus 33 compacted daily files. Fail if slowdown stays under 1.2x.
- **H4 (Incremental backfill and fault recovery):** Single-day backfill finishes at least 5x faster than full refresh, and 7/7 fault-injection tests pass deterministically. Fail if any test misses a fault.

## Stages 04–09: Execution and Quality Gates

| Gate | Deliverable | Status |
|---|---|---|
| G1 Business understanding | Decision owner, requirements, SLA targets | Passed |
| G2 Problem structuring | MECE branches and falsifiable hypotheses H1–H4 | Passed |
| G3 Data quality | SHA-256 check, row conservation, anomaly audit | Passed |
| G4 Analytical validation | `check.sql` (17 exact checks), `pytest` suite | Passed |
| G5 Insight quality | Measured vs modeled boundary documented | Passed |
| G6 Storytelling and STE | 4 PNGs, ASD-STE100 lint, plain case study | In progress |
| G7 Recommendations | Compared alternatives, rollout owner, stop rules | In progress |
| G8 Export QA | Build, type check, lint, Playwright verification | Pending |

## Scope Boundary

Measured metrics come from the real January 2025 NYC TLC Parquet file (3,475,226 rows) on one local machine. Twelve-month cloud cost figures use public list pricing and serve as modeled planning assumptions rather than actual invoices.
