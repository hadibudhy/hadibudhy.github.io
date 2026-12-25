# Data Quality Validation Report

**Dataset:** `nyc_taxi_january_2025.parquet` (`3,475,226` rows, SHA-256 `9af277e4c0d3f9deb30644da822981e1e7df6af58313170fd3aa8a474485488a`) + `nyc_taxi_zones.csv` (`265` zones, SHA-256 `1a99e105092230f8620f301edcca7f80d3080642ff404d28ed957d3fa222c8ed`).

## 1. Row Conservation Proof

| Layer | Rows | Share | Notes |
|---|---:|---:|---|
| Bronze (raw partitioned) | 3,475,226 | 100.0000% | 33 daily `pickup_date` partitions (`2024-12-31` to `2025-02-01`) |
| Silver (validated) | 3,474,961 | 99.9924% | Preserves Flex-Fare, delayed uploads, boundary trips, and reversals |
| Quarantine (isolated) | 265 | 0.0076% | Corrupt meter/clock rows tagged with `quarantine_reason` |
| **Conservation delta** | **0** | **0.0000%** | Exact: `Bronze == Silver + Quarantine` |

### Quarantine Breakdown (Mutually Exclusive Primary Reason)
- `negative_duration`: **124** rows (`tpep_dropoff_datetime < tpep_pickup_datetime`)
- `distance_over_200mi`: **121** rows (note: 122 raw rows exceed 200 miles; 1 also had negative duration or >24h duration)
- `duration_over_24h`: **20** rows (`> 86,400` seconds)

## 2. Real Upstream Anomalies Preserved with Explicit Flags

| Anomaly / Schema Pattern | Rows | Pipeline Handling |
|---|---:|---|
| Flex-Fare (`payment_type = 0`) metered nulls | 540,149 (15.54%) | Preserved via split contract; `is_flex_fare = TRUE` |
| Financial reversals (`fare_amount <= 0` or `total_amount <= 0`) | 145,548 (`-$1,328,968.71`) | Preserved for net accounting; `is_financial_reversal = TRUE` |
| Zero/non-positive trip distance | 90,893 | Preserved (cancellations/flat-rate adjustments) |
| Store-and-forward delayed uploads (`store_and_fwd_flag = 'Y'`) | 7,646 | Preserved; `is_delayed_upload = TRUE` |
| Out-of-month boundary pickups (`2024-12-31`: 21, `2025-02-01`: 1) | 22 | Preserved in own date partition; `is_out_of_month_boundary = TRUE` |
| 7-column natural-key collision (`2025-01-22 21:56:45`) | 1 pair | Resolved by adding `trip_distance` + `passenger_count` to `trip_sk` |
| Unmapped zone IDs (`PULocationID`/`DOLocationID`) | 0 | 100% FK integrity against 265 zones |

## 3. Vendor Accounting Reconciliation Audit

- **Vendor 2 (Curb, disjoint additive):** `2,237,709` / `2,268,379` metered rows (`98.65%`) reconcile to `total_amount` within `$0.02` using direct summation.
- **Vendor 1 (CMT, embedded `extra`):** Naive summation matches only **8.97%** (`605,788` mismatches) because `congestion_surcharge` ($2.50) and `cbd_congestion_fee` ($0.75) are embedded inside `extra`. After vendor normalization, match rate rises to **99.99%** (**39** remaining mismatches across `665,456` metered rows), preventing **$1,837,256.00** in double-counted surcharges in January 2025 alone.

## 4. NYC CBD Congestion Fee Rollout Audit (Launch: Jan 5, 2025)

- **Positive charges (`+$0.75`):** `2,246,495` trips
- **Reversals (`-$0.75`):** `6,553` trips
- **Net January collection:** **`$1,679,956.50`**
- **Pre-launch exception (`2025-01-04 21:58–23:59`):** `401` trips totaling **`$300.75`**, flagged `is_pre_launch_cbd_fee = TRUE` in `mart_cbd_congestion_reconciliation`.
- **Late-month reversal surge:** Daily CBD reversals jumped from **16–34/day** (Jan 5–26) to **1,016–1,348/day** (Jan 27–31), surfaced directly by the daily mart for upstream vendor investigation.

## 5. Automated Fault-Injection Test Matrix

| ID | Injected Fault | Expected Behavior | Observed Result | Latency | Status |
|---|---|---|---|---:|---|
| FI-01 | Dropped `fare_amount` column | Fail fast at Bronze schema gate | Blocked before transform | 72.52 ms | PASS |
| FI-02 | Orphan `PULocationID = 999` | Quarantine bad row, keep valid | Quarantined 1, kept 1 | 370.27 ms | PASS |
| FI-03 | Negative duration clock error | Quarantine corrupt clock row | Quarantined 1; 0 in Silver | 365.92 ms | PASS |
| FI-04 | Duplicate replay + double ingest | Deduplicate idempotently | Silver=2, dup quarantined=1 | 682.86 ms | PASS |
| FI-05 | Transient `OSError` (fails 2x) | Exponential backoff retry | Recovered on attempt 3 | 33.01 ms | PASS |
| FI-06 | Crash before Gold stage | Resume skipping Bronze/Silver | Skipped 2 stages; Gold passed | 396.39 ms | PASS |
| FI-07 | Zone rename (SCD Type 2) | Expire old row, insert current | 2 versions, 1 current | 108.10 ms | PASS |

## 6. Independent SQL Cross-Check

`python projects/nyc-mobility-lakehouse/check.py` ran `check.sql` directly against the immutable raw Parquet and CSV inputs and verified **17/17 exact metric matches**.
