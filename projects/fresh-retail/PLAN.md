# Decision protocol · FreshRetailNet-50K

## Decision before method

A fresh grocery operations lead can check a limited number of store–product combinations before the next trading week. Which should they check for recurring gaps in availability? Should the forecasting team also exclude affected days when it projects sales?

This is a strategic, retrospective analysis. The source profile and the published paper informed this protocol. The existing local source audit had already exposed evaluation dates, row counts and aggregate stockout counts. I set the following comparisons before running the candidate rankings. This is an internal design record, not an external preregistration.

**Scope.** Use the fixed set of 50,000 store–product pairs. Assume one equally costly weekly review per selected pair. A 10% capacity (5,000 reviews) is an illustration. Test 5% and 20% too. Assume daily files through Tuesday are available before Wednesday planning. No evidence establishes actual capacity, ordering deadlines or lead time.

## Issue tree and priorities

Start with a population of store–product days. Each contains 16 hourly flags in the count window. The three branches below are disjoint and exhaust all valid counts. Stop on a broken key, calendar, array, flag or reconciliation. Do not turn malformed data into zeroes.

| Node | Branch | Owner and potential action |
|---|---|---|
| A | Zero flagged hours | Forecasting compares observed sales here, with an explicit warning about selection. |
| B | 1–15 flagged hours | Availability desk reviews repeated partial-day interruptions. Split B into selected and unselected store–product pairs to measure coverage. |
| C | 16 flagged hours | Check assortment, listing status, delivery and telemetry before assuming unmet demand. Keep this work outside the modelled review capacity. |

The unit changes from a day for classification to a pair for review. The same pair can have days in multiple states. The policy comparison assigns each B hour to exactly one side of the queue. Within B, flag hours with sales and flag hours without sales are complementary. Product and store breakdowns are separate views of those same hours.

1. **P0 · Measurement.** Verify the timestamps and classify A/B/C before scoring. A positive hour can contain a flag. The flag does not specify the fraction of an hour unavailable.
2. **P1 · Routing.** Focus effort on B because it is directly observable and combines trading and interruption signals. Compute the concentration curve and a hindsight ceiling. Do not assume that 20% of pairs explain 80% of exposure.
3. **P1 · Feasibility.** Compare regional and store workloads before proposing a pilot. Monitor other types of gaps as guardrails.
4. **P2 · Ordering.** Check one low-cost sales adjustment before making a broader forecast recommendation. Stop before pricing, unconstrained lost sales, margin or optimized order quantities. The release lacks the required counterfactual, supply and cost records.

## Hypotheses and decision gates

The primary metric is the share of next week's B flagged hours attached to the reviewed pairs. The numerator is an opportunity for inspection. There is no assumption that those hours can be prevented.

- **H1 · Recurrence.** Last week's B hours should rank next week's B exposure better than all flagged hours if long closures distort the list. Compare the two at equal capacity. Also show prior zero-sales days and the expected random share. Support requires a positive paired gap in at least three of four development weeks and the final week, with both final cluster intervals above zero. A consistently negative gap rejects the claim. Otherwise mark it inconclusive.
- **H2 · Forecast value.** Recent trends, full-day interruptions and sales history may add information beyond a single historical count. Compare a fixed small boosted-tree forecast with the best transparent historical rule by mean development capture. Candidates are trailing 7 and 28 days of B hours, trailing 7 days of all flags and trailing 7 days of zero window sales. Break ties in that order. Require an improvement of at least one percentage point at 10% capacity in three development weeks and the final week, with both final paired intervals above zero. This is a proposed complexity hurdle, not an observed cost. If the final estimate and both upper limits miss the hurdle, reject the material-gain hypothesis. Otherwise report uncertainty or instability. No tuning on the final week.
- **H3 · Local execution.** Planners might have fixed local quotas. Re-rank the selected transparent rule within stores, prorating the same 5,000 slots by store assortment with largest remainders. Support the claim that the cost is small only if the mean development and final loss are each at most one point and both final upper bounds stay below one point. Reject if both lower bounds exceed one point. Otherwise treat the trade-off as inconclusive. Repeat at 5% and 20%.
- **H4 · Sales planning.** Excluding flagged historical days might prevent depressed sales from biasing the plan. Compare the four-week same-weekday mean against a mean using only historical A days, falling back to the ordinary mean if none qualify. Also test last week's same weekday. Predict normalized sales inside 06:00–21:59. Support a blanket change only if the adjusted mean reduces pooled WAPE in at least three development weeks and the final week on both all days and A days. Check final store and product intervals. A consistent, clearly adverse result for either population rejects a blanket change. Otherwise mark it inconclusive. This does not estimate latent demand.

## Validation design

- Consecutive non-overlapping Wednesday–Tuesday weeks start 29 May, 5 June, 12 June and 19 June 2024. Use the publisher's 26 June–2 July week once for final comparisons. Compare methods on identical rows within each population.
- Fit on expanding completed weeks only. Start training origins 34 days into the file with 28 days of history. Exclude future flags, weather, discounts, sales, current-day features and identifiers. Use the same simple model settings throughout. Rank by descending score with a fixed seeded tie order. Check sensitivity to alternative ties.
- Examine uncertainty with 2,000 paired bootstrap draws separately over stores and products. Keep the trained scores and assigned lists fixed. These are conditional sensitivity intervals. They cannot quantify variation over new weeks or eliminate shared city or calendar shocks.
- Examine full-window flags, partial flags without simultaneous sales, and consecutive identical capacities. Audit concentration and performance across product groups and store segments defined using prior data. A robust review rule is not an instruction to buy more.
- The follow-up is a shadow queue with buyers, then a randomized operational pilot if data quality, lead time, workload and avoidable causes permit. Decide using availability outcomes with waste and contribution guardrails. Until measured, operational and financial outcomes remain pending.

## Follow-up after the first comparison

The initial comparison showed a positive pooled gap but a product interval spanning zero. The second pass therefore checks the mix of the selected pairs. These checks are exploratory. They do not select a new model or change the gates.

- Round trailing 28-day sales to six decimals before splitting at the pair median to avoid splitting numerical ties. Break down review counts and gains across these groups. Re-rank the model with the same number of slots in each sales group as the transparent rule.
- Compare methods under identical per-store quotas. Reweight future flagged hours by each pair's past 28-day sales as a proxy for operational priority. The weights are themselves censored and cannot estimate lost demand.
- Check the gap after dropping each product in turn, and check daily and city concentration. Do not treat multiple views of the same evaluation week as independent replications.
- Preserve score and selection outputs locally. An independent SQL query will reconstruct the comparison from the source snapshots. Stop after this review unless a calculation or data-contract defect requires correction.
