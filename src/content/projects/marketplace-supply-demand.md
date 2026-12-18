---
title: "Can trip counts justify driver incentives?"
date: 2026-08-29
categories: [growth analytics]
tags: ["Python","SQL","Marketplace metrics"]
excerpt: "Two breakdowns reconciled to 4,965,012 trips in one week. A separate monthly comparison showed driver counts fell 4.2% in the first half of 2025 and rose 4.0% in the second."
problem: "A busy hour could mean strong demand, plentiful drivers or both. I checked whether New York’s public trip and driver reports could locate a shortage before committing incentive spend."
result: "Two breakdowns reconciled to 4,965,012 trips in one week. A separate monthly comparison showed driver counts fell 4.2% in the first half of 2025 and rose 4.0% in the second."
featured: false
kind: completed
artifactLabel: Product analytics
codePath: tree/master/projects/growth-analytics/02-marketplace-supply-demand
published: true
caseId: marketplace-experience
primaryTrack: product-analytics
secondaryTracks: [analytics-engineering]
displayOrder: 12
evidenceManifest: /data/evidence/marketplace-experience.json
evidenceVisuals:
  - /images/growth-hvf-hourly.png
  - /images/growth-hvf-weekday.png
  - /images/growth-hvf-monthly-supply.png
  - /images/growth-hvf-monthly-matched.png
  - /images/portfolio-marketplace-measurement.svg
---

## Start with the requests we cannot see

A request can fail to match, match and cancel, or reach pickup. A dispatched-trip record tells us little about the first two paths. A quiet hour could have few requests or too few drivers. I checked whether the available activity data could distinguish those explanations.

I grouped the [NYC high-volume for-hire records](https://data.cityofnewyork.us/resource/4p5c-cbgn.json) for 1–7 February 2019 by pickup hour and separately by weekday. All 24 hours and seven days were present. Both totals matched.

![Across seven days, 18:00 had the most recorded trips at 334,713. The low was 59,285 at 04:00.](/images/growth-hvf-hourly.png)

![Saturday led with 866,393 records, followed by Friday with 860,161. Tuesday had 576,476.](/images/growth-hvf-weekday.png)

The evening peak suggests a window to investigate. One observation for each weekday cannot establish a recurring pattern or tell us how many requests went unserved.

## Annual averages conceal a reversal

The [TLC monthly reports](https://www.nyc.gov/site/tlc/about/aggregated-reports.page) cover a separate period. I kept the 2024–2025 series apart from the 2019 week. Average trips per day rose 2.0%, while the average monthly count of unique drivers fell just 0.1%.

![Monthly reports averaged 654,410 trips per day in 2024 and 667,537 in 2025. Average daily hours per driver rose from 6.35 to 6.38.](/images/growth-hvf-monthly-supply.png)

I paired each 2025 month with the same month in 2024 to reduce seasonal mismatch. Trips per day rose in both halves on average. Driver counts moved in opposite directions.

![From January to June, trips rose 0.7% and drivers fell 4.2%. From July to December, trips rose 3.3% and drivers rose 4.0%.](/images/growth-hvf-monthly-matched.png)

## Recommendation

Hold incentive spending steady on this evidence. Collect 28 days of requests, matches, cancellations, pickup waits, completed trips and online driver minutes by zone and 15-minute interval. Look first for repeated low fulfillment alongside long waits and limited online supply.

If that pattern persists, alternate incentive and control periods across comparable zones with a washout between periods. Size the test for a minimum useful change in fulfilled requests. At the planned end, compare incremental contribution with incentive cost and check adjacent zones, driver earnings and wait times. Stop if trips merely move across boundaries.

## Technical notes

![The public reports provide activity and monthly supply proxies. They omit the complete request funnel and simultaneous online availability.](/images/portfolio-marketplace-measurement.svg)

The [queries and chart code](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/02-marketplace-supply-demand/src/analyze_api.py) group the week twice. Annual comparisons average the 12 monthly reports equally. The half-year diagnostic averages six separate year-over-year percentage changes. The [snapshot check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) verifies all three input hashes.
