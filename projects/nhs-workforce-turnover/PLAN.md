# NHS Workforce Turnover Review Protocol

**Decision.** An NHS People & Workforce Analytics team must set its quarterly retention review queue for `2026-27`. Should it prioritize organizations and segments using crude overall turnover, or separate workforce composition, rotational training/structural reorganizations, and within-group attrition?

## MECE Issue Tree

1. **Temporal & structural regime (`Turnover 1`, 17 annual periods, `2009-10` to `2025-26`)**
   - National trajectory: post-pandemic peak (`2021-22`), three-year moderation, and `2025-26` uptick (`+0.38 pp` FTE).
   - Staff-group persistence: frontline clinical (`Nurses & health visitors`, `Midwives`, `Ambulance`) vs rotational training grades (`Foundation Year 1/2`, `Specialty Registrar`, `Core Training`) vs corporate/management (`Managers`, `Senior managers`, `Central functions`).
   - Regional persistence vs convergence across the 7 NHSE regions.
2. **Demographic & contract composition (`Turnover 2`, England, 17 annual periods)**
   - Age-band curve (`Under 25` through `65 and over`) and headcount (`HC`) vs full-time equivalent (`FTE`) divergence.
3. **Organization benchmarking & mix adjustment (`Turnover benchmarking 1 & 2`, `2025-26` annual & `Sep-26` monthly)**
   - Population and definition boundary: separate Integrated Care Boards (`ICBs`, undergoing structural mergers) and unmatched trusts from the `201` matched NHS provider trusts (`Acute`, `Mental Health`, `Community Provider Trust`, `Ambulance`), and account for the exclusion of Resident doctors in org-level benchmarking.
   - Simpson's paradox / indirect standardization: separate staff-group mix from within-group leaving across provider clusters and individual trusts.
   - Annual vs single-month (`Sep-26`) volatility check.
4. **Forecasting & review-queue design**
   - Five-year rolling backtest (`2021-22` to `2025-26`) across `7 regions × 11 non-overlapping staff groups`.
   - Review-queue agreement, minimum FTE guardrails, and outcome evaluation criteria.

## Priorities Before Comparison

1. Verify SHA-256 digests of `nhs-turnover.zip` and `nhs-benchmark.zip` against `analysis_data/portfolio-sources/sources.json` without modifying the archives.
2. Check key uniqueness, missingness, disclosure suppression, `HC` vs `FTE` reconciliation, and numerator/denominator definitions (`Leavers / Mean(Start, End)`).
3. Separate structural reorganizations (ICBs and unmatched trusts) and rotational training grades from ongoing provider-trust attrition before ranking organizations.
4. Keep observational boundaries explicit: aggregate turnover records cannot identify individual departure reasons or prove that an intervention will reduce leaving.

## Registered Competing Hypotheses

- **H1 (2025-26 Rebound Driver).** The `2025-26` national FTE turnover uptick (`+0.38 pp`) was driven primarily by `NHS infrastructure support` (`Managers`, `Senior managers`, `Central functions`) rather than frontline clinical groups.
  - *Supported* if infrastructure support accounts for `>50%` of the net national FTE leaver-rate increase while `Nurses & health visitors` and `Midwives` each change by `<0.25 pp`. *Rejected* if clinical frontline groups account for `>50%`.
- **H2 (Regional Convergence).** Regional turnover gaps have narrowed, making region alone a weaker prioritization signal in `2025-26` than staff group or provider cluster.
  - *Supported* if the `2025-26` regional range (max minus min FTE rate) is `<50%` of the 17-year mean regional range and smaller than both the non-rotational staff-group spread and provider-cluster spread.
- **H3 (Simpson's Paradox / Staff-Mix Effect).** Crude turnover differences across the `201` matched provider trusts and their clusters are primarily driven by staff-group composition rather than within-group leaving.
  - *Supported* if staff-mix differences explain `>50%` of the Mental Health vs Acute gap or shift `>=20%` (`>=4` trusts) of the Top-20 review queue. *Rejected* if within-group rates explain `>50%` of the cluster gap and Top-20 overlap is `>=18/20`.
- **H4 (Time-Series Forecast Backtest).** A 3-year trailing mean forecasts next-year `region × staff group` FTE turnover with lower pooled WAPE than a naive 1-year persistence rule across the 5-year holdout (`2021-22` to `2025-26`).
  - *Supported* if the 3-year trailing mean beats 1-year persistence in `>=4 of 5` holdout years and on pooled 5-year WAPE. *Inconclusive* if neither rule wins in `>=4 of 5` years.

## Implementation & Outcome Evaluation Plan

- **Owner:** Regional People Analytics & Trust HR Workforce Planning leads.
- **Trigger:** Flag matched provider trusts (`>=500` mean FTE) with mix-adjusted excess turnover `>= +2.0 pp` above expected rate (or `SMR >= 1.25`) for two consecutive quarters, excluding known trust/ICB mergers.
- **Follow-up data:** Collect internal exit-interview themes, internal-transfer vs NHS-exit splits, bank/agency backfill hours, and vacancy rates before designing retention actions.
- **Cadence & guardrails:** Quarterly review; never rank trusts on single-month (`B2`) snapshots alone; evaluate any pilot retention intervention via stepped-wedge or matched-peer comparison before system-wide rollout.
