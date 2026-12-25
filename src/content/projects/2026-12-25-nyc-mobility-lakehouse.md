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
excerpt: "A layered data platform stops $1.84M in double-counted fees and runs daily updates 17.9× faster."
problem: "City taxi teams load millions of trips from different meter companies each month. Simple scripts drop valid Flex-Fare revenue, double-count Vendor 1 fees, and read full months for daily checks."
result: "The platform keeps 100% of rows and lifts Vendor 1 match rates to 99.99% ($1.84M overcount stopped). It cuts disk size 6.84×, speeds daily updates 17.9×, and catches 7/7 test errors."
decision: "Store daily ZSTD Parquet files with DuckDB, separate Flex-Fare rules, fix vendor fee math, and run steps with saved checkpoints."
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

## Summary

City taxi finance teams use trip files from different meter companies to check revenue and track new fees. When two companies record fees differently or a job stops halfway, reports silently lose money or count fees twice. A reliable data platform must catch bad rows early, protect real revenue, and restart cleanly after a crash.

This project designs, builds, and tests a nine-layer **Medallion lakehouse** (raw Bronze, cleaned Silver, and report-ready Gold storage). Across **3,475,226** real NYC Yellow Taxi trips from January 2025, it keeps **100%** of rows and stops **$1,837,256.00** in double-counted Vendor 1 fees. It also shrinks disk space **6.84×** and runs one-day updates **17.9×** faster than a full rebuild.

## Business problem and engineering challenges

Three real problems make this data harder than a simple loading job. First, **Vendor 1 (CMT)** hides the **$2.50** congestion fee and **$0.75** central business district (CBD) fee inside the `extra` column. **Vendor 2 (Curb)** lists each fee separately. Using one simple sum across both companies breaks revenue checks.

Second, **Flex-Fare trips (`payment_type = 0`)** leave five meter-only columns empty (`passenger_count`, `RatecodeID`, `store_and_fwd_flag`, `congestion_surcharge`, and `Airport_fee`). A simple script that drops empty rows deletes **540,149** paid trips (**15.54%** of all trips).

Third, NYC started its **$0.75** CBD congestion fee on **January 5, 2025**. Teams needed a clear check for early charges, late uploads (`7,646` trips), and dates outside January (`22` trips). They also needed a separate error folder for broken clock or GPS rows (`265` trips).

### Requirements and scope

| Requirement | Target | Scope note |
|---|---|---|
| Row balance | Bronze = Silver + Error folder | Measured on 3,475,226 real rows |
| Data freshness | Under 2 days delay (`prod`) | Checked automatically |
| Full run speed | Under 300s (`prod`), 60s (`dev`) | Measured on one local machine |
| One-day update | Under 10s for 1 day | Safe full-day file swap |
| Safety rules | Hide secrets + folder guard | Zero raw data committed |

This project measures all counts, fee totals, speed tests, and error tests locally on the January 2025 NYC TLC file. Twelve-month cloud cost figures are list-price estimates, not real bills.

## System design and choices

The platform splits storage, query work, and step control across nine layers. **ZSTD Parquet** saves files openly on disk. **DuckDB** runs fast SQL queries without a paid server. A **Python runner** handles retries, saved progress, and one-day updates.

![Nine-layer Medallion lakehouse diagram linking sources, ingestion, Bronze, Silver, Quarantine, Gold star schema, contracts, checkpoints, logs, and finance marts](/images/nyc-mobility-architecture.png)

Every design choice favors simplicity over hype. I skipped a paid cloud warehouse because local testing cannot easily share private logins. I also skipped live streaming (Kafka and Flink) because TLC posts batch files and finance checks totals once a day. Daily date folders (`pickup_date=YYYY-MM-DD`) avoid both full-month reads and tiny scattered files.

## Data quality, vendor fees, and the Jan 5 rollout

In the Silver layer, the job keeps every valid trip and sets aside only broken rows. Instead of dropping Flex-Fare blanks, the rule splits nine required trip fields from five meter-only fields. Out of **3,475,226** Bronze rows, **3,474,961** move to clean Silver. The job moves **265** broken rows to a separate error folder (`124` negative trip times, `121` spikes over 200 miles, and `20` trips over 24 hours). Zero rows vanish silently.

A fixed unique trip key (`trip_sk`) also solves a rare clash. Seven standard columns match once (`2025-01-22 21:56:45`), differing only in `passenger_count` and `trip_distance`. Adding both columns protects that real trip while blocking exact copies.

![Two-panel chart showing Vendor 1 reconciliation rising from 8.97% to 99.99% and daily Jan 5 CBD fee collections](/images/nyc-mobility-dq-reconciliation.png)

Fixing Vendor 1's fee math gave the biggest business win. Under one simple sum, **Vendor 1** matched `total_amount` on only **8.97%** of metered trips (`605,788` mismatches). Subtracting hidden fees from `extra` keeps raw Bronze untouched and lifts accuracy to **99.99%** (**39** mismatches). That fix stops **$1,837,256.00** in double-counted fees in one month.

The Gold CBD report (`mart_cbd_congestion_reconciliation`) tracks **$1,679,956.50** in net January fees across **2,246,495** charges and **6,553** refunds. It flagged **401** early charges on **January 4** (`21:58–23:59`, **$300.75**). It also caught refunds jumping from **16–34/day** earlier to **1,016–1,348/day** on **January 27–31**.

## Speed and cost gains

Local DuckDB tests on **3,475,226** rows show that file layout matters as much as SQL tuning. **ZSTD Parquet** shrinks monthly disk size from **348.1 MB** (CSV) to **50.9 MB** (**6.84×** smaller). It also cuts full-read time from **731.7 ms** to **23.3 ms** (**31.3×** faster).

![Horizontal bar charts comparing CSV versus Parquet storage sizes and query latency across compacted 33 daily partitions, unpartitioned ZSTD, and 667 small micro-files](/images/nyc-mobility-benchmarks.png)

Splitting files by `pickup_date` lets single-day queries skip **96.45%** of monthly bytes (**1.85 MB** read vs **52.2 MB** total). On the other hand, **667** tiny files slowed full-month reads **8.31×** (`323.3 ms` vs `38.9 ms`) and daily reads **12.3×** (`225.1 ms` vs `18.3 ms`).

Structured logs caught two slow steps during build. Saving each Silver day once in memory cut Silver time in half. Updating only the target day in Gold `fct_trips` cut one-day updates to **3.88 seconds**, which is **17.9×** faster than the **69.46-second** full rebuild.

## Error tests and estimated cloud cost

Data jobs break from missing columns, disk hiccups, and mid-run crashes. An automated test adds seven real errors inside temporary folders and checks that every recovery step works.

![Seven-row automated fault-injection matrix showing all scenarios passing locally alongside modeled 12-month cloud storage and scan costs across 1× to 10× fleet scale](/images/nyc-mobility-fault-matrix.png)

Every error behaved as planned. Dropping `fare_amount` stopped loading before cleaning began. Unknown zone ID `999` and negative trip times moved to the error folder while valid rows stayed safe. A fake disk error recovered on try three after short waits. A crash before Gold restarted from `run_ledger.json`, skipping Bronze and Silver. Renaming JFK Airport tested **SCD Type 2** (keeping old and new zone history) on `dim_zone`.

To estimate cloud cost without a real bill, the right panel uses public list prices (`$0.023/GB-month` storage, `$5/TB` read, 20 queries/day). At **10×** growth (**34.8M trips/month**), estimated 12-month cost drops from **$127.28** (CSV) to **$1.54** (daily ZSTD Parquet).

## Recommendation

The Data Platform Lead should run daily multi-vendor loads on **daily ZSTD Parquet files with DuckDB**, split Flex-Fare rules, and saved-checkpoint step control.

| Option | Verdict | Why |
|---|---|---|
| One simple reload script | Reject | Drops 540,149 Flex-Fare trips and double-counts $1.84M of Vendor 1 fees |
| Paid cloud warehouse now | Wait | Adds bills and logins before monthly data passes 50 GB |
| Daily layered lakehouse | **Adopt** | Protects revenue, catches 7/7 errors, and moves easily to Trino or Snowflake later |

**Rollout plan and safety checks:**
- **Owner:** Data Platform Lead and Finance Analytics Lead.
- **Step 1:** Run daily loads with a safe 7-day re-run window to catch late meter uploads.
- **Step 2:** Send alerts when error rows pass **1.0%**, data lags over **2 days**, or refunds spike like January 27–31.
- **Step 3:** Review `dim_zone` history monthly and report sudden Vendor 1 fee changes right away.
- **Growth trigger:** Keep open Parquet files and move from DuckDB to Trino, Athena, or Snowflake later. Make that move once monthly data passes **50 GB** or users pass **20**.

## Limitations and takeaway

This local study covers one month (**January 2025**) of public yellow taxi data. It cannot prove live multi-user speed, cloud logins, or real cloud bills. Two trade-offs stay open:

1. **Larger Silver files:** Saving `trip_sk` as a 64-letter text string grew Silver to **197.5 MB** versus **52.2 MB** in Bronze. Using a compact binary key will cut storage nearly **3×**.
2. **Dev speed target:** The full 33-day rebuild took **69.46s**. It beat the **300s** live target yet missed the strict **60s** dev target by **9.5s**.

**Key takeaway.** Good data engineering protects revenue accuracy and crash recovery first, using the simplest open setup that passes real error tests.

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
