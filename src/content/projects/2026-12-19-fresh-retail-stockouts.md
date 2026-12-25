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
excerpt: "A FreshRetailNet-50K backtest across 898 stores shows how to spread weekly review slots fairly—and why deleting stockout days actually worsens sales forecasts."
problem: "A grocery team can review only a fraction of its 50,000 store–product pairs each week. Which pairs deserve review first, and should planners drop stockout days when forecasting sales?"
result: "Splitting 5,000 weekly review slots across stores reached 896 stores instead of 855 while trimming partial-day stockout coverage by just 0.08 pp (15.01% to 14.93%). Meanwhile, dropping flagged stockout days raised forecast error in every single test week."
decision: "Pilot a 28-day partial-day ranking inside each store and compare it in parallel against a gradient-boosted model before changing order quantities."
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

## Why empty shelves create two costly mistakes

Fresh grocery buyers walk a tightrope every week. Order too little and shelves run dry, costing sales. Order too much and perishable food spoils. When a buyer can inspect only **5,000** of **50,000** store–product pairs per week, picking the *right* queue—and not overreacting to noisy zero-sales days—matters enormously.

Using Dingdong's **FreshRetailNet-50K** dataset (`4.85 million` daily store–product rows across `898` stores and `865` products), I checked three practical questions: which stockout alerts are real operational interruptions, does a simple rolling rule match a machine learning model on the weekly review list, and should planners erase stockout days when forecasting demand?

## Zero sales and full-day flags need separate triage

Every day records 24 hourly sales and availability slots; I confirmed the published stockout count matches the **16 daytime slots (06:00–21:59)** on all 4.85 million rows.

Looking at `200,760` training days with **zero sales**, **148,045** carried stockout flags across *all 16 daytime hours*. Full-day outages often point to delisted items, feed glitches, or missed deliveries rather than unexpected demand spikes.

| Day type | Final week, pair-days | First action |
|---|---:|---|
| No daytime flags | 206,562 | Check ordinary sales forecasts |
| 1–15 flagged hours | 130,897 | Investigate recurring interruptions |
| All 16 hours flagged | 12,541 | Verify the listing, feed and delivery |

I focused the buyer review queue on **partial-day interruptions** (`1–15` flagged hours), which generated **813,375 of 1,014,031** flagged hours in the final week (`26 June–2 July 2024`). Note that `31,277` flagged hours still logged a sale in the same hour—so flags reveal interrupted availability, not exact lost units.

![Over two-thirds of partial-day stockout flags (568,018 of 813,375) occurred between 16:00 and 21:59, pointing teams to check afternoon replenishment before the evening rush.](/images/fresh-retail-timing.png)

## A simple 28-day rule reaches nearly every store

Across four consecutive development weeks, ranking by the **prior 28 days of partial-day flags** beat shorter 7-day baselines (`16.23%` mean coverage at 5,000 slots). Carrying it into the final holdout week revealed a clean operational trade-off:

| List for 5,000 reviews | Flagged hours covered | Stores reached |
|---|---:|---:|
| Prior week’s zero-sales days | 86,732 | 895 |
| Prior week’s total flags | 114,398 | 882 |
| Prior week’s partial-day flags | 120,291 | 835 |
| 28-day rule, central | 122,074 | 855 |
| 28-day rule, local | 121,449 | 896 |
| Boosted model, central | 130,736 | 871 |

Allocating the 5,000 slots *proportionally to each store's assortment* brought **41 more stores** onto the weekly review list (**896** vs **855**) at a tiny cost of **625 fewer flagged hours** (`14.93%` vs `15.01%`). Small stores (`<=50` products) gained coverage (**14.22% → 16.31%**), while large stores dipped modestly (**15.27% → 14.47%**). Importantly, switching the goal to *all* flags (including full-day outages) flipped the winner: last week's total flags covered **18.0%**, beating the model's **13.9%**.

## The boosted model looks promising—but uncertainty crosses zero

Next, I trained a **LightGBM** model using only past sales, interruptions, and discounts to predict each pair's next seven days of partial-day flags. In the final week, the model covered **16.07%** versus **15.01%** for the central 28-day rule—**8,662 additional flagged hours**.

Yet uncertainty checks tell a more cautious story. Resampling *whole stores* gave a tight positive confidence interval (`+0.70` to `+1.42 pp`). Resampling *whole products*—which accounts for items behaving alike across hundreds of stores—widened the interval to **−0.23 to +2.42 pp**, crossing zero. Moreover, **8,180 of the 8,662 extra hours** came from lower-volume pairs at or below median prior sales; weighting flags by sales volume cut the lead in half (**1.06 → 0.51 pp**).

![The LightGBM model led the 28-day rule by 1.06 pp, yet the 95% interval crossed zero when resampling whole products (−0.23 to +2.42 pp) because items move together across stores.](/images/fresh-retail-uncertainty.png)

## Dropping stockout days actually hurt sales forecasts

Many teams assume deleting flagged stockout days produces a "cleaner" baseline sales forecast. I tested that assumption by comparing next week's actual sales against a four-weekday rolling average—first keeping all history, then dropping flagged days whenever at least one clear day existed.

Deleting flagged history **worsened forecast error in all five test weeks**. In the final week, weighted absolute percentage error (**WAPE**) rose from **40.31% to 41.91%** (compared to `42.88%` for last week alone). Although aggregate underprediction eased slightly (**−8.98% → −7.60%**), individual pair errors grew—and `19,783` pairs lost *every* clear matching weekday. Even on the `206,562` final-week days with *no* flags, error crept up (`36.96%` → `37.33%`).

![Excluding stockout days from historical averages raised forecast error in every test week, pushing final-week WAPE from 40.31% to 41.91%.](/images/fresh-retail-sales-error.png)

## What this means for supply chain teams

Even an omniscient list with perfect hindsight could only inspect **25.22%** of partial-day flagged hours inside 5,000 weekly slots—so buyer review lists complement, rather than replace, broader inventory monitoring. Starting with a transparent local 28-day rule avoids paying ML maintenance overhead until the product-level advantage proves durable, and keeping flagged days in forecast baselines avoids degrading store-level accuracy.

## Recommendation

**Start with a local 28-day partial-day review list and keep order quantities under buyer control.**

1. **Weeks 1–2 · Validate the alerts.** Store operations should compare flags against active listings, inventory balances, deliveries, and shelf checks—including a random sample outside the list—to measure actionable issues per review hour.
2. **Weeks 3–6 · Shadow the boosted model.** Run local 28-day quotas while logging LightGBM suggestions separately. Have reviewers inspect a blinded sample of disagreements across both busy products and small stores.
3. **Before rollout · Test a real intervention.** Randomize comparable stores or supply groups to standard practice versus the review workflow, sized to a finance-approved minimum gain with frozen thresholds.
4. **At readout · Gate expansion on net contribution.** Expand only if verified unavailability falls and net contribution improves after waste, markdowns, and labor.

## Limitations and takeaway

No live pilot has run. The dataset rescales sales units and omits margins, waste costs, actual stock balances, supplier lead times, and unmet orders. It supports queue prioritization and forecast testing—not optimal order quantities or profit claims.

**Key takeaway.** Splitting 5,000 weekly slots locally reaches nearly every store at virtually zero coverage cost, LightGBM's extra flags skew toward lower-volume items with product-level uncertainty crossing zero, and deleting stockout days makes ordinary sales forecasts worse.

## Technical notes

**Hypothesis review.** Partial vs total flags: inconclusive (`+0.72 pp`, product CI `−2.56` to `+3.71`). LightGBM advantage: inconclusive (product CI crosses zero). Local store quotas: supported (upper bounds `0.50` by store and `0.45` by product, both `< 1.0 pp`). Dropping flagged history: rejected (error rose in all five weeks).

**Source and backtest.** Dingdong-Inc and Wang et al. (2025), [FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) ([paper](https://arxiv.org/abs/2505.16319), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Files hold `865` product IDs (`90` training days, `7` evaluation days per pair, zero duplicates). Note the paper abstract reports `863`. Backtest origins started Wednesday 29 May and advanced seven days per step. Weather, future promotions, and actual future flags never enter forecasts.

**Intervals and metrics.** WAPE divides total absolute error by total observed sales; bias uses forecast minus observed. Bootstrap intervals resample whole stores or whole products `2,000` times with paired lists fixed.

[Analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fresh-retail/PLAN.md) · [Code and run instructions](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/fresh-retail) · [DuckDB checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/fresh-retail/check.sql) · [Aggregate results](/data/fresh-retail-metrics.json)
