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
excerpt: "An analysis of 17 years of NHS England turnover and 201 provider trusts separates corporate restructuring from within-group attrition."
problem: "A workforce analytics team must set its quarterly retention review queue for 2026-27. Should it rank organizations by crude turnover, or separate staff-group mix, rotational training, and structural reorganizations?"
result: "NHS infrastructure support accounted for 53.6% of the 2025-26 national turnover uptick (+5,903 FTE leavers), while within-group leaving—not staff mix—explained 80% of the 2.04 pp Mental Health versus Acute provider gap."
decision: "Screen the 25 provider trusts with >= +2.0 pp mix-adjusted excess turnover, exclude restructuring ICBs from clinical rankings, and collect exit-theme and transfer data before trialing interventions."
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

## Management roles drove the 2025-26 national uptick

Across 17 annual periods (`2009-10` to `2025-26`), NHS England Hospital and Community Health Services (HCHS) FTE turnover peaked at **12.04%** in `2021-22`, eased for three consecutive years to **9.40%** in `2024-25`, and ticked up to **9.78%** (`10.23%` headcount) in `2025-26` (+5,903 net FTE leavers).

Decomposing that `+0.38 pp` rebound supports **H1**: **NHS infrastructure support** accounted for **53.6%** of the net national increase (`+3,162` FTE leavers). `Managers` jumped `+4.46 pp` (`7.87%` to `12.34%`), `Senior managers` rose `+3.91 pp` (`8.55%` to `12.46%`), and `Central functions` rose `+1.87 pp` (`9.50%` to `11.37%`). Frontline clinical groups barely moved (`Nurses & health visitors` `+0.13 pp` to `7.98%`; `Midwives` `+0.09 pp` to `9.30%`; `HCHS doctors` `+0.02 pp` to `13.23%`).

![17-year NHS England annual turnover and 2024-25 to 2025-26 shift by staff group showing Managers (+4.46 pp), Senior managers (+3.91 pp), and Central functions (+1.87 pp) driving 53.6% of the net rise.](/images/nhs-turnover-rebound.png)

Regional differences narrowed over time, supporting **H2**. The 7-region FTE turnover range compressed from a 17-year average of **2.75 pp** down to **0.83 pp** in `2025-26` (`9.47%` Midlands to `10.29%` South West), making region alone a weaker prioritization signal than staff group or organization cluster.

## Staff mix does not explain the provider cluster gap

Organization-level benchmarking (`2025-26`) covers **253** distinct organizations, but **22** lack matched start-and-end denominators (`16` start-only, `6` end-only—mostly merging Integrated Care Boards) and **30** matched ICBs average **34.44%** FTE turnover due to structural reorganization. Separating those leaves **201 matched NHS provider trusts** (`133` Acute, `46` Mental Health, `12` Community, `10` Ambulance) averaging **8.74%** FTE turnover (excluding Resident doctors).

Indirectly standardizing all 201 provider trusts against national provider staff-group rates rejects **H3** (that crude differences merely reflect workforce mix). Mental Health (`10.38%`) exceeds Acute (`8.34%`) by **2.04 pp**, of which staff-group mix accounts for only **0.41 pp (20%)** while within-group leaving accounts for **1.63 pp (80%, SMR = 1.143 vs 0.961)**. Across individual trusts, the Top-20 crude and mix-adjusted excess lists overlap **20 of 20** (Spearman $\rho = 0.97$), with **25** trusts (`>=500` FTE) exceeding `+2.0 pp` mix-adjusted excess.

![Indirect staff-mix standardization across 201 matched NHS provider trusts showing Mental Health at 10.38% vs 9.08% expected and 25 trusts at or above +2.0 pp excess turnover.](/images/nhs-turnover-mix-adjustment.png)

## Age patterns and forecast backtest

Turnover follows a sharp U-shaped age curve in `2025-26`: `Under 25` (**15.97%**) and `25–34` (**15.12%**, `355,062` FTE) leave at roughly double the `35–44` rate (**7.74%**) and triple the `45–54` rate (**4.62%**), before rising for retirement (`65+`: **22.62%**). Across `77` `region × staff group` series over a 5-year holdout (`2021-22` to `2025-26`), a 3-year trailing mean beat 1-year persistence in only **1 of 5 years** (`11.55%` vs `11.13%` pooled WAPE), leaving **H4** inconclusive because multi-year smoothing lags regime shifts.

![2025-26 England FTE turnover U-curve by age band and 5-year holdout backtest across 77 region by staff-group series comparing 1-year persistence and 3-year trailing mean WAPE.](/images/nhs-turnover-age-backtest.png)

## Recommendation

**Build the quarterly HR retention review queue around mix-adjusted excess turnover (`>= +2.0 pp` at `>=500` FTE) on matched provider trusts, rather than crude all-organization rates.**

1. **Owner & trigger.** Regional People Analytics flags matched provider trusts (`>=500` mean FTE) with `>= +2.0 pp` mix-adjusted excess turnover (`25` trusts in `2025-26`) for two consecutive quarters, keeping ICBs (`34.44%`) and merging trusts in a separate restructuring track.
2. **Follow-up evidence.** Before designing retention actions, trust HR teams should pair these flags with internal exit-interview themes, inter-trust transfer vs NHS-exit splits, vacancy rates, and bank/agency backfill hours.
3. **Cadence & guardrails.** Review quarterly rather than reacting to single-month (`Sep-26`) snapshots. Do not infer individual departure causes or roll out retention programs system-wide without a matched-peer or stepped-wedge evaluation.

## Technical notes

**Sources & hashes.** Pinned NHS England HCHS September 2026 releases under the UK Open Government Licence: `nhs-turnover.zip` (`212,235` rows across 3 tables, SHA-256 `00e41676...ea1cfef`) and `nhs-benchmark.zip` (`19,737` rows across annual and monthly tables, SHA-256 `7d577df0...c328a3e1`). Turnover rates use `Leavers / Mean(Start, End)` FTE and are reported alongside headcount (`HC`) where relevant.

**Data quality & DuckDB verification.** All 5 tables passed key-uniqueness checks with zero non-numeric suppression markers (omitted zero-leaver cells are treated as `0`). National series (`17` periods) and the `201`-provider cluster standardization were independently verified in DuckDB SQL (`check.sql` / `check.py`). Organization benchmarking excludes Resident doctors from `HCHS Doctors` and includes inter-trust moves, so its `8.74%` provider rate is not directly interchangeable with the `9.78%` national NHS-sector exit rate.

**Limitations.** Aggregate counts cannot identify why individuals leave, separate voluntary resignations from retirement/redundancy, or establish that any retention intervention will reduce turnover.

[Analysis protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/nhs-workforce-turnover/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/nhs-workforce-turnover) · [All aggregate results](/data/nhs-workforce-turnover-metrics.json)
