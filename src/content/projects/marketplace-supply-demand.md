---
title: "Can trip counts justify driver incentives?"
date: 2026-08-29
capabilities:
  - data-analytics
domains:
  - operations
  - product-growth
tags: ["Python","SQL","Marketplace metrics"]
excerpt: "Nearly 5 million NYC ride-hail trips show when pickups peaked—and a flat annual driver average (-0.1%) hides a sharp first-half drop (-4.2%) and second-half recovery (+4.0%)."
problem: "A busy hour can mean strong demand, plentiful drivers, or both. Do New York's public trip and driver reports actually prove a driver shortage worth funding incentives for?"
result: "Pickups peaked at 18:00 (334,713 trips) and on Saturday (866,393), while flat 2024–2025 driver totals (-0.1%) hid an H1 drop (-4.2%) and H2 rebound (+4.0%). Neither dataset reveals unfulfilled rider requests."
decision: "Hold incentive spending steady until zone-level requests, waits, cancellations, and live online driver minutes are logged together."
featured: false
kind: completed
codePath: tree/master/projects/growth-analytics/02-marketplace-supply-demand
published: true
caseId: marketplace-experience
displayOrder: 12
evidenceManifest: /data/evidence/marketplace-experience.json
evidenceVisuals:
  - /images/growth-hvf-hourly.png
  - /images/growth-hvf-weekday.png
  - /images/growth-hvf-monthly-supply.png
  - /images/growth-hvf-monthly-matched.png
  - /images/portfolio-marketplace-measurement.svg
---

## Why completed trips cannot prove a driver shortage

When a ride-hailing team sees a huge evening rush, it is tempting to launch driver bonuses immediately. Yet a completed trip only counts *successful* matches. It cannot show how many riders gave up when no driver arrived, or how many quiet hours had zero riders versus zero drivers.

Using two separate **New York City TLC** public datasets—`4,965,012` high-volume for-hire trips from **1–7 February 2019** and monthly citywide reports from **2024–2025**—I tested whether public data can locate a supply shortage, and checked whether annual averages hide seasonal swings.

## Pickups peak on evenings and weekends—but miss invisible demand

Grouping the February 2019 week cleanly across all 24 hours and seven days reconciles to **4,965,012 recorded trips**. Activity peaks sharply during the **18:00 commute (334,713 trips)**—over `5.6×` the **04:00 low (59,285)**—and on **Saturday (866,393)** and **Friday (860,161)** versus **Tuesday (576,476)**.

![Across 1–7 February 2019, recorded pickups peaked at 18:00 (334,713 trips)—over five times the 04:00 low of 59,285.](/images/growth-hvf-hourly.png)

![Saturday (866,393) and Friday (860,161) led the week by roughly 50% over Tuesday (576,476)—yet one week alone cannot measure recurring unmet demand.](/images/growth-hvf-weekday.png)

Those peaks flag *when* to investigate, not *where* to pay bonuses. A single winter week cannot prove recurring shortages or reveal failed requests.

## Flat annual averages hide a dramatic mid-year reversal

Keeping the newer **2024–2025 TLC monthly reports** strictly separate from 2019 reveals a classic averaging trap. At the annual level, **daily trips rose 2.0%** (`654,410 → 667,537`) while **average monthly unique drivers slipped just 0.1%** (daily hours per driver edged up `6.35 → 6.38`).

![Annual citywide averages make 2024–2025 look nearly flat for supply: trips per day rose 2.0% while monthly unique drivers dipped just 0.1%.](/images/growth-hvf-monthly-supply.png)

Pairing every 2025 month directly against the *exact same month* in 2024 blows that flat story apart:
- **January–June 2025:** trips rose **+0.7%** while unique drivers **fell −4.2%**.
- **July–December 2025:** trips rose **+3.3%** while unique drivers **rebounded +4.0%**.

![Matched year-over-year months expose opposite supply regimes: drivers fell 4.2% in H1 2025, then jumped 4.0% in H2 2025—completely erased by the −0.1% annual mean.](/images/growth-hvf-monthly-matched.png)

## What this means for marketplace operations

Funding driver bonuses based on completed trips—or an annual citywide driver count—risks paying extra during periods when supply is already rebounding, while missing localized evening deficits where riders actually bounce.

## Recommendation

**Hold incentive budgets steady until you measure the full request-to-pickup funnel at zone and 15-minute resolution.**

1. **Instrument the missing funnel.** Collect 28 days of rider requests, match rate, cancellations, pickup wait times, completed trips, and live online driver minutes by zone and 15-minute block.
2. **Locate true deficits.** Target only recurring windows pairing *low fulfillment* with *long waits* and *thin online supply*.
3. **Test with switchbacks.** Alternate incentive and control windows across comparable zones (with a washout gap). Judge on incremental contribution net of bonus cost, checking whether trips simply shifted from neighboring zones.

## Limitations and takeaway

![Public TLC releases record completed trips and monthly supply proxies—they omit unfulfilled requests, wait times, and simultaneous online drivers.](/images/portfolio-marketplace-measurement.svg)

Without request-level records or real-time online supply, neither dataset can quantify unmet demand or prove that incentives add incremental trips.

**Key takeaway.** Public trip counts reveal *when* New York rides, and matched months exposed a hidden `8.2 pp` swing in driver supply (`−4.2% → +4.0%`). Still, paying driver bonuses requires measuring the *unseen* requests first.

## Technical notes

**Reconciliation and method.** The [analysis script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/02-marketplace-supply-demand/src/analyze_api.py) reconciles both weekly groupings to `4,965,012`. Annual changes compare equal-weighted 12-month means; half-year figures average six matched month-over-month YoY percentages. All three input hashes pass [recheck_sources.py](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py).
