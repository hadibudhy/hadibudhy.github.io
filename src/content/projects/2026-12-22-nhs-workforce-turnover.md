---
title: "Which NHS turnover signals warrant HR review?"
date: 2026-12-22
capabilities:
  - data-analytics
  - business-intelligence
  - data-science
domains:
  - people-hr
  - healthcare
tags: ["Python", "DuckDB", "Workforce analytics"]
excerpt: "Seventeen years of NHS England data show corporate restructuring and management exits—not frontline clinicians—drove the 2025-26 turnover uptick."
problem: "A workforce analytics team must set its quarterly retention review queue for 2026-27. Should it rank organizations by headline turnover, or separate staff mix, age patterns, and corporate reorganizations?"
result: "Infrastructure support drove 53.6% of the 2025-26 national turnover uptick (+5,903 FTE leavers). Across 201 provider trusts, within-group leaving—not staff mix—explained 80% of the 2.04 pp gap between Mental Health and Acute trusts."
decision: "Flag the 25 provider trusts with >= +2.0 pp mix-adjusted excess turnover, keep restructuring ICBs out of clinical rankings, and gather exit-theme data before trialing retention programs."
featured: true
published: true
caseId: nhs-workforce-turnover
kind: flagship
codePath: tree/master/projects/nhs-workforce-turnover
displayOrder: -3
evidenceManifest: /data/evidence/nhs-workforce-turnover.json
evidenceVisuals:
  - /images/nhs-turnover-rebound.png
  - /images/nhs-turnover-mix-adjustment.png
  - /images/nhs-turnover-age-backtest.png
header:
  teaser: /images/nhs-turnover-mix-adjustment.png
---

## Why headline turnover misleads HR teams

When national healthcare turnover rises, the instinct is to launch retention reviews at every hospital with a high headline rate. That approach wastes HR bandwidth if the jump reflects corporate reorganizations, younger staff demographics, or different mixes of roles rather than preventable frontline departures.

Using 17 years of NHS England workforce statistics (`2009-10` to `2025-26`) plus organization-level benchmarking for **253** entities, I tested three questions: which staff groups drove the latest uptick, whether workforce mix explains gaps between trust types, and how well historical averages forecast next year's exits.

## How I separated restructuring from real attrition

I tracked **full-time equivalent (FTE)** turnover (`Leavers ÷ Mean(Start, End)`) rather than mixing FTE with headcount. In the organization benchmark, I separated merging Integrated Care Boards (ICBs) from **201 matched provider trusts** (`133` Acute, `46` Mental Health, `12` Community, `10` Ambulance).

To test whether a trust's high rate simply reflects *who* it employs, I used **indirect standardization**—comparing each trust's actual leavers against the leavers expected if every staff group left at the national average rate. A **Standardized Mortality/Leaver Ratio (SMR)** above `1.0` means more departures than staff mix alone predicts.

## Management roles drove the 2025-26 national uptick

After peaking at **12.04%** in `2021-22`, NHS England Hospital and Community Health Services (HCHS) FTE turnover eased for three straight years to **9.40%** in `2024-25`, then edged up to **9.78%** (`10.23%` headcount) in `2025-26`—**+5,903 net FTE leavers**.

That `+0.38 pp` rebound did not come from wards or clinics. **NHS infrastructure support** accounted for **53.6%** of the net national increase (`+3,162` FTE leavers):
- `Managers` jumped **+4.46 pp** (`7.87%` to `12.34%`)
- `Senior managers` rose **+3.91 pp** (`8.55%` to `12.46%`)
- `Central functions` rose **+1.87 pp** (`9.50%` to `11.37%`)

By contrast, frontline clinical groups barely shifted: `Nurses & health visitors` rose `+0.13 pp` to `7.98%`, `Midwives` rose `+0.09 pp` to `9.30%`, and `HCHS doctors` rose `+0.02 pp` to `13.23%`. Meanwhile, regional spreads compressed from a 17-year average of **2.75 pp** down to **0.83 pp** in `2025-26` (`9.47%` Midlands to `10.29%` South West), making geography alone a weak filter for HR attention.

![After three years of decline, turnover ticked up +0.38 pp in 2025-26—with Managers (+4.46 pp), Senior managers (+3.91 pp), and Central functions (+1.87 pp) driving 53.6% of the net rise.](/images/nhs-turnover-rebound.png)

## Staff mix does not explain the Mental Health gap

At the organization level, crude rankings are badly distorted by restructuring. Of **253** organizations, **22** lacked matched start-and-end counts (`16` start-only, `6` end-only—mostly merging ICBs), and **30** matched ICBs averaged **34.44%** FTE turnover due to administrative reorganization. Setting those aside left **201 matched provider trusts** averaging **8.74%** FTE turnover (excluding Resident doctors).

Across those trusts, Mental Health (**10.38%**) exceeded Acute (**8.34%**) by **2.04 pp**. Staff-group mix explained only **0.41 pp (20%)** of that gap, while **within-group leaving explained 1.63 pp (80%)** (`SMR = 1.143` vs `0.961`). At the individual trust level, the Top-20 crude and mix-adjusted excess lists overlapped **20 of 20** (Spearman $\rho = 0.97$). Overall, **25** trusts (`>=500` FTE) exceeded **+2.0 pp** mix-adjusted excess turnover.

![Mental Health trusts lost staff at 10.38% versus 9.08% expected from their staff mix, and 25 provider trusts exceeded +2.0 pp mix-adjusted excess turnover.](/images/nhs-turnover-mix-adjustment.png)

## Age curves and simple forecasting limits

Turnover in `2025-26` follows a sharp U-shaped curve by age. Early-career staff leave fastest—`Under 25` (**15.97%**) and `25–34` (**15.12%**, `355,062` FTE)—roughly double the `35–44` rate (**7.74%**) and triple the `45–54` rate (**4.62%**), before retirement pushes `65+` back up to **22.62%**.

For budgeting, I tested whether a 3-year trailing average beats last year's rate across `77` `region × staff group` series over a 5-year holdout (`2021-22` to `2025-26`). Using **weighted absolute percentage error (WAPE)**, the 3-year mean won in only **1 of 5 years** (`11.55%` vs `11.13%` pooled error). Multi-year smoothing lags sharp regime shifts like post-pandemic normalization.

![Turnover follows a sharp U-shape peaking at 22.6% for age 65+ and ~15–16% for under-35s (left). Last year's rate outperformed a 3-year average in 4 of 5 holdout years (right).](/images/nhs-turnover-age-backtest.png)

## What this means for the business

Reacting to raw NHS-wide headlines would misdirect funding toward clinical wards when management and central-function restructuring drove over half of the uptick. On the other hand, assuming Mental Health's higher turnover is just a "role-mix artifact" would miss a genuine **1.63 pp** within-group retention gap concentrated in a manageable shortlist of 25 trusts.

## Recommendation

**Build the quarterly HR retention review queue around mix-adjusted excess turnover (`>= +2.0 pp` at `>=500` FTE) on matched provider trusts, not crude all-organization rates.**

1. **Separate restructuring from retention.** Track merging ICBs (`34.44%`) on a dedicated restructuring ledger. Flag matched provider trusts (`>=500` mean FTE) exceeding `+2.0 pp` mix-adjusted excess turnover (`25` trusts in `2025-26`) for two consecutive quarters.
2. **Collect root-cause context before spending.** Have flagged trust HR teams pair these quantitative signals with exit-interview themes, inter-trust transfer vs NHS-exit splits, vacancy rates, and bank/agency backfill hours.
3. **Evaluate on a quarterly cadence.** Avoid reacting to single-month (`Sep-26`) snapshots, and test retention programs with matched-peer or stepped-wedge comparisons before system-wide rollout.

## Limitations and takeaway

Aggregate counts cannot tell why individual staff left, separate voluntary resignations from redundancy or retirement, or prove that any retention program will reduce exits. Also note that organization benchmarking excludes Resident doctors and counts inter-trust moves, so its `8.74%` provider average is not interchangeable with the `9.78%` national NHS-sector exit rate.

**Key takeaway.** Separating reorganizations from within-group attrition turns a noisy national headline into a focused 25-trust review list—while showing that the latest uptick came from management roles, not frontline clinics.

## Technical notes

**Hypothesis review.** **H1** (infrastructure support drove the 2025-26 uptick): supported (`53.6%`, `+3,162` FTE). **H2** (regional gap narrowed): supported (`2.75 pp` average to `0.83 pp`). **H3** (staff mix explains the provider gap): rejected (`80%` within-group). **H4** (3-year trailing mean beats 1-year persistence): inconclusive (`1 of 5` years).

**Sources and hashes.** Pinned NHS England HCHS September 2026 releases under the UK Open Government Licence: `nhs-turnover.zip` (`212,235` rows across 3 tables, SHA-256 `00e41676...ea1cfef`) and `nhs-benchmark.zip` (`19,737` rows across annual and monthly tables, SHA-256 `7d577df0...c328a3e1`).

**Data quality and verification.** All 5 tables passed key-uniqueness checks with zero non-numeric suppression markers (omitted zero-leaver cells are treated as `0`). National series (`17` periods) and the `201`-provider cluster standardization were independently verified in DuckDB SQL (`check.sql` / `check.py`).

[Analysis protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nhs-workforce-turnover/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/nhs-workforce-turnover) · [All aggregate results](/data/nhs-workforce-turnover-metrics.json)
