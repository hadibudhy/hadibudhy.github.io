---
title: "Which grocery stockouts should buyers review first?"
date: 2026-12-19
capabilities:
  - data-science
  - data-analytics
  - data-engineering
  - business-intelligence
domains:
  - supply-chain
  - operations
tags: ["Python","DuckDB","LightGBM","Time series"]
excerpt: "A FreshRetailNet-50K backtest compares weekly review lists across 898 grocery stores and tests whether removing stockout days improves sales forecasts."
problem: "A grocery team can review only a fraction of its store–product pairs each week. I tested which pairs to check first and whether the same signals should change the sales forecast."
result: "In a one-week backtest, dividing 5,000 review slots among stores put 896 stores on the list instead of 855. Coverage of partial-day stockout flags fell from 15.01% to 14.93%."
decision: "Pilot a 28-day ranking within each store. Compare it with the model before changing order quantities."
featured: true
published: true
caseId: fresh-retail
kind: flagship
codePath: tree/master/projects/fresh-retail
displayOrder: 0
evidenceManifest: /data/evidence/fresh-retail.json
evidenceVisuals:
  - /images/fresh-retail-timing.png
  - /images/fresh-retail-uncertainty.png
  - /images/fresh-retail-sales-error.png
header:
  teaser: /images/fresh-retail-timing.png
---

## Why zero sales can mislead a buyer

A fresh grocery buyer faces two costs. Too little stock can interrupt sales. Too much can spoil. Before recommending larger orders, I asked which interruptions the team could reasonably investigate.

[Dingdong’s FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) pairs normalized sales with hourly availability flags. Each day has 24 slots. I verified that the published stockout count exactly matches the 16 slots from 06:00 to 21:59 across all **4.85 million rows**.

Of 200,760 training days with zero sales over 24 hours, 148,045 had flags in all 16 daytime slots. Those records could include supply failures, inactive listings or recording problems. A buyer needs to distinguish these before ordering more.

| Day type | Final week, pair-days | First action |
|---|---:|---|
| No daytime flags | 206,562 | Check ordinary sales forecasts |
| 1–15 flagged hours | 130,897 | Investigate recurring interruptions |
| All 16 hours flagged | 12,541 | Verify the listing, feed and delivery |

These groups cover all 350,000 store–product days in the final week. Partial days accounted for **813,375 of 1,014,031** flagged hours. I prioritized them because the record also shows some availability that day. Full-day exceptions need a separate operational check outside the assumed review budget.

![From 16:00 through 21:59, the file recorded 568,018 of 813,375 partial-day flags. Check the afternoon delivery and stock records before the evening peak.](/images/fresh-retail-timing.png)

A flag does not tell us how long a shelf was empty. In the final week, 31,277 flagged daytime slots also recorded sales. A sale and a stockout could occur within the same hour. We cannot count those hours as lost orders.

## A simple rule reached nearly every store

I compared four low-cost lists over four consecutive development weeks. Ranking by the previous 28 days of partial-day flags had the highest mean coverage, **16.23%** at 5,000 reviews. I carried that rule into the publisher’s final week, 26 June to 2 July 2024.

| List for 5,000 reviews | Flagged hours covered | Stores reached |
|---|---:|---:|
| Prior week’s zero-sales days | 86,732 | 895 |
| Prior week’s total flags | 114,398 | 882 |
| Prior week’s partial-day flags | 120,291 | 835 |
| 28-day rule, central | 122,074 | 855 |
| 28-day rule, local | 121,449 | 896 |
| Boosted model, central | 130,736 | 871 |

Store teams have different workloads. I split the same 5,000 places in proportion to the number of products represented at each store, then ranked pairs within each store. This brought **41 more stores** into the list for **625 fewer flagged hours**. The mean coverage cost across development weeks was 0.24 points. The final store and product uncertainty intervals both kept that cost below the proposed one-point tolerance.

Smaller stores also benefited in this simulation. In stores with at most 50 products in the sample, coverage rose from 14.22% to 16.31%. In larger stores it fell from 15.27% to 14.47%. Monitor that trade-off before expanding.

The objective matters. When I included full-day flags in the outcome, last week’s total flags covered **18.0%** of all flagged hours, ahead of the model’s **13.9%**. Use a different queue if the priority is prolonged outages.

## Did the model earn a place in planning?

I trained a small LightGBM model to predict each pair’s next seven days of partial-day flagged hours. I used only prior sales, interruptions and discount history. I proposed a one-point coverage gain as a minimum to justify the extra maintenance. No measured cost makes that threshold universal.

The model cleared one point in each development week. In the final week it covered **16.07%**, versus **15.01%** for the central 28-day rule. That represents **8,662 additional flagged hours on the list**. Both lists contain historical records. The comparison cannot tell us how many interruptions a buyer could prevent.

![The observed lead was 1.06 percentage points. The 95% interval ran from +0.70 to +1.42 when resampling stores and from −0.23 to +2.42 when resampling products.](/images/fresh-retail-uncertainty.png)

The product interval includes zero. Results for items sold across many stores can move together. Before paying to operate the model, I would want more weeks and evidence that the gain translates into useful interventions.

### Where the gain came from

Pairs at or below the median prior sales volume contributed **8,180 of the 8,662 extra hours**. Higher-volume pairs contributed 482. Weighting flags by prior sales reduced the advantage from 1.06 to 0.51 points. That weighting is a sensitivity check. Past sales can themselves be suppressed by outages.

Holding the number of slots in each sales group equal to the rule’s allocation left the model at 130,741 hours. Moving more slots into the lower group alone cannot explain the advantage. Within-store rankings showed a similar gain, with the same uncertainty across products.

## Should planners drop stockout days from forecasts?

A tempting response is to ignore historical days with any flags. I compared next week’s recorded sales with the average of the last four matching weekdays. The alternative excluded flagged history when at least one clear day remained.

![Excluding flagged history increased weighted absolute percentage error in all five weeks. In the final week it rose from 40.31% to 41.91%. The previous week alone scored 42.88%.](/images/fresh-retail-sales-error.png)

The adjustment did ease aggregate underprediction, from **−8.98% to −7.60%**. But the individual forecasts missed by more overall. Removing days also left 19,783 predictions without a clear historical match. For those I kept the ordinary mean.

Even on the 206,562 final-week days without flags, error moved from 36.96% to 37.33%. The product interval for that difference crossed zero. Clear days are a selected sample. Neither test tells us what customers would have bought during an actual stockout.

## Recommendation

**Start with a review list. Keep order quantities under buyer control.** Even a list built with perfect hindsight could cover only 25.22% of partial-day flags in 5,000 places. Keep broader stock monitoring active.

1. **Weeks 1–2 · Validate the alerts.** Store operations should compare the flags with active listings, inventory balances, deliveries and shelf checks. Measure causes, review minutes and the share buyers can act on. Check a random sample outside the list.
2. **Weeks 3–6 · Run both lists in parallel.** Supply planning should use local quotas and record the boosted model’s suggestions separately. Have reviewers assess a blinded sample of disagreements. Compare actionable issues per review hour, including busy products and small stores.
3. **Before rollout · Test a real intervention.** Randomize comparable stores or shared supply groups to usual practice or the review process. Size the trial using baseline variation and a minimum useful gain agreed with finance. Freeze the duration and thresholds before starting.
4. **At the planned readout · Decide whether to expand.** Require lower verified unavailability per eligible trading hour and positive incremental contribution after waste, markdowns and labor. Monitor full-day outages, substitution and workload. Stop if a guardrail breaches its agreed limit.

No pilot has run. The file lacks margins, waste, actual balances, lead times and unmet orders. It supports prioritization and forecast testing. It cannot establish recovered sales, optimal quantities or profit.

## Technical notes

**Hypothesis review.** I set the gates in the analysis plan after profiling the files and before scoring candidate lists. The one-point tolerances are planning assumptions.

- **Partial versus total flags — inconclusive.** The seven-day partial count led by 0.72 points. The product interval spanned −2.56 to +3.71.
- **Model advantage — inconclusive.** The product interval included zero despite gains across all five weeks.
- **Local quotas — supported here.** Both upper bounds on the coverage cost stayed below one point, at 0.50 by store and 0.45 by product.
- **Exclude flagged sales history — rejected here.** Overall absolute error rose in every weekly comparison.

**Source and definitions.** The [paper](https://arxiv.org/abs/2505.16319) describes online orders, warehouse records and weather data from 18 Chinese cities. The [data card](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/blob/main/README.md) and files contain 865 product IDs. The paper abstract reports 863. I used the pinned files. Every pair has 90 training days and seven evaluation days with no duplicate dates. Sales sum across the 24 slots. Weather, future promotions and actual future flags never enter the forecasts.

**Backtest.** The first Wednesday origin was 29 May. I advanced seven days for each comparison. The model trained on four completed weekly targets at the first origin and eight at the last. Each score used a trailing 28-day window. I used the same seeded tie order across methods. The final week was reserved for policy comparisons after source profiling. Follow-up sales-group checks are exploratory.

**Metrics.** Coverage is the sum of target hours on the selected pairs divided by all target hours that week. Each pair can contribute up to 105 hours. Sales forecasts target normalized sales during the same 16 daily slots. Weighted absolute percentage error divides total absolute error by total observed sales. Bias uses signed forecast minus observed sales in the numerator. The intervals resample whole stores or whole products 2,000 times, keeping paired lists fixed. They do not include refitting or future-week uncertainty.

**Reproduce.** The [analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fresh-retail/PLAN.md), [code and run instructions](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/fresh-retail), [independent DuckDB checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fresh-retail/check.sql) and [aggregate results](/data/fresh-retail-metrics.json) document the calculations. The next validation needs another season, actual availability audits and a costed pilot.

Source credit goes to Dingdong-Inc and Wang et al. (2025), FreshRetailNet-50K, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I derived the weekly lists, forecasts and graphics from the published data.
