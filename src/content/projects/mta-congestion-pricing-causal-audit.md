---
title: "Can these crossings isolate a policy effect?"
date: 2026-08-29
categories: [growth analytics]
tags: ["Python","statsmodels","Causal inference"]
excerpt: "The estimated pre-policy gap trend changed sign when I shortened the window. Both intervals included zero, leaving the comparison too uncertain for pricing decisions."
problem: "Before recommending a pricing change, I checked whether seven other New York crossings provided a credible baseline for three crossings exposed to congestion pricing."
result: "The estimated pre-policy gap trend changed sign when I shortened the window. Both intervals included zero, leaving the comparison too uncertain for pricing decisions."
decision: "Withhold pricing changes pending a credible comparison and route-level data."
featured: false
kind: completed
artifactLabel: Product analytics
codePath: tree/master/projects/growth-analytics/03-congestion-pricing-causal-impact
published: true
caseId: mta-comparator-audit
primaryTrack: experimentation-growth
secondaryTracks: [product-analytics, analytics-engineering]
displayOrder: 13
evidenceManifest: /data/evidence/mta-congestion-audit.json
evidenceVisuals:
  - /images/growth-mta-event-study.png
  - /images/growth-mta-pretrend-test.png
  - /images/portfolio-mta-panel-scope.svg
  - /images/portfolio-mta-causal-boundary.svg
header:
  teaser: /images/growth-mta-event-study.png
---

## What would traffic have done without the policy?

New York congestion pricing began on 5 January 2025. To use other crossings as a comparison, I would need a good reason to expect the groups to follow similar trends without the policy. I checked the pre-policy gap before estimating any change.

I used [MTA car crossings](https://catalog.data.gov/dataset/mta-bridges-and-tunnels-hourly-crossings-beginning-2019) from January 2019 through May 2026. The exposed group contains RFK Manhattan, Queens–Midtown Tunnel and Hugh L. Carey Tunnel. Each facility receives equal weight within its group.

![Relative to the week before launch, the earlier weekly gap ranged from −0.047 to +0.101 log points in the displayed pre-policy window.](/images/growth-mta-event-study.png)

A changing gap can reflect temporary closures, seasonality or different travel patterns. The chart alone cannot establish a trend. I tested a linear slope, then changed the lookback period to check its stability.

## Does the conclusion depend on the window?

| Weeks before launch | Annual slope in log points | 95% interval | p-value |
|---|---:|---:|---:|
| All 314 | +0.0155 | −0.0047 to +0.0358 | 0.133 |
| Last 104 | −0.0045 | −0.0303 to +0.0213 | 0.733 |

![The full-window slope is compatible with zero and also with a positive trend. It measures the pre-policy gap only.](/images/growth-mta-pretrend-test.png)

The shorter window puts less weight on older traffic regimes. Its slope changes sign, but the intervals overlap. These checks neither demonstrate a difference between slopes nor rule out a trend large enough to matter commercially.

![The panel has 27,080 daily observations and 3,880 weekly observations across ten facilities. The event chart uses only 26 weeks on either side of launch.](/images/portfolio-mta-panel-scope.svg)

## Recommendation

Do not change ride prices or incentives from this comparison. A transport team should define a tolerable pre-trend, test placebo dates and check diversion to comparison roads before adopting a baseline. Repeat the analysis with weather, construction and transit disruptions.

Even a credible traffic comparison needs route-level toll exposure and platform data to guide pricing. Review requests, cancellations, passenger prices, driver pay and contribution over an agreed post-policy window. Withhold attribution if placebo changes or spillovers exceed the agreed tolerance.

## Technical notes

![Car crossings do not identify who paid a toll or whether a rider requested a trip.](/images/portfolio-mta-causal-boundary.svg)

I checked unique facility-days and aggregated into Sunday-start weeks. The first and last calendar weeks are partial. I averaged `log(1 + weekly car crossings)` across facilities within each group and subtracted the comparison mean from the exposed mean. The event chart subtracts the week −1 gap. Each point is a single weekly contrast.

The [original slope](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/03-congestion-pricing-causal-impact/src/analyze_mta_comparator.py) and [short-window check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) both use heteroskedasticity and autocorrelation consistent standard errors with 26 weekly lags. Neither estimates a policy effect.
