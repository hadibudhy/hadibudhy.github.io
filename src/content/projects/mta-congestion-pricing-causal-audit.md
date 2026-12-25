---
title: "Can these crossings isolate a policy effect?"
date: 2026-08-29
capabilities:
  - data-analytics
domains:
  - public-policy
  - operations
tags: ["Python","statsmodels","Causal inference"]
excerpt: "Before measuring New York congestion pricing's impact, a comparator audit found unstable pre-policy slopes—and wide spread across individual bridges and tunnels."
problem: "Before recommending a pricing change around New York congestion pricing, do seven unexposed crossings provide a reliable baseline for the three crossings entering the toll zone?"
result: "The pre-policy gap trend reversed sign from +0.0155 (314 weeks) to −0.0045 (104 weeks), both 95% intervals crossed zero, and dropping a single crossing swung the recent slope from −0.0154 to +0.0016."
decision: "Withhold pricing or incentive changes based on this comparison until a credible baseline, placebo checks, and route-level toll exposure data exist."
featured: false
kind: completed
codePath: tree/master/projects/growth-analytics/03-congestion-pricing-causal-impact
published: true
caseId: mta-comparator-audit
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

## Why you must audit the baseline before measuring impact

When a major policy like **New York congestion pricing** launches (`5 January 2025`), analysts often jump straight to a "before versus after" comparison against nearby facilities. That shortcut only works if the comparison bridges and tunnels would have followed the *same* traffic trend without the toll (**parallel trends**).

Using **MTA daily car crossings** across `10` facilities (`January 2019–May 2026`), I deliberately stopped *before* claiming any policy effect—testing whether the seven comparison crossings track the three toll-zone crossings (**RFK Manhattan**, **Queens–Midtown Tunnel**, and **Hugh L. Carey Tunnel**) stably enough to trust.

## The pre-policy gap moved before the toll even started

Plotted relative to the week immediately before launch (`week −1`), the traffic gap between exposed and comparison crossings swung from **−0.047 to +0.101 log points** *before* congestion pricing took effect. Construction, temporary closures, seasonality, or shifting commute habits can easily create swings that look like policy impacts later.

![Even before congestion pricing began on 5 January 2025, the weekly gap between exposed and comparison crossings swung from −0.047 to +0.101 log points relative to week −1.](/images/growth-mta-event-study.png)

## Changing the lookback window flipped the trend—and intervals stayed wide

To test stability formally, I fit a linear pre-policy slope (with **HAC standard errors** that account for week-to-week autocorrelation) over two lookback windows:

| Weeks before launch | Annual slope in log points | 95% interval | p-value |
|---|---:|---:|---:|
| All 314 | +0.0155 | −0.0047 to +0.0358 | 0.133 |
| Last 104 | −0.0045 | −0.0303 to +0.0213 | 0.733 |

![The full 314-week pre-policy slope (+0.0155) and short 104-week slope (−0.0045) both span zero—neither proves parallel trends nor rules out a commercially meaningful drift.](/images/growth-mta-pretrend-test.png)

Shortening the window flips the estimated slope from positive (`+0.0155`) to negative (`−0.0045`), while *both* 95% intervals remain wide enough to include both zero and sizable traffic shifts.

## Individual crossings hide wide spread behind the group average

Averaging three exposed facilities against seven comparisons also masks sharp divergence across individual bridges and tunnels:
- **Over 314 weeks:** comparison slopes stretched from **−0.0071** (Cross Bay Bridge) to **+0.1861** (Verrazzano-Narrows Bridge), while exposed slopes spanned **+0.0511 to +0.0728**.
- **Over the last 104 weeks:** exposed slopes spanned **+0.0013 to +0.0352**, while comparisons spanned **+0.0016 to +0.0527**.
- **Leave-one-out fragility:** dropping a single exposed crossing shifted the 104-week gap slope from `−0.0045` to **−0.0154** (without RFK Manhattan), **+0.0003** (without Queens–Midtown), or **+0.0016** (without Hugh L. Carey).

![The full dataset spans 27,080 daily and 3,880 weekly observations across 10 facilities, yet the event chart views only ±26 weeks around launch.](/images/portfolio-mta-panel-scope.svg)

## What this means for pricing and policy decisions

Reporting a confident "% drop caused by congestion pricing" from this comparator group would rest on shaky ground. One bridge alone changes the sign of the pre-trend, and aggregate car counts say nothing about which riders actually entered the toll zone or changed platforms.

## Recommendation

**Withhold pricing or driver-incentive changes based on this comparison until a stronger baseline and route-level data are in place.**

1. **Pre-test any replacement baseline.** Define a tolerable pre-trend threshold in advance, run placebo launch dates, check whether traffic diverted *onto* comparison crossings, and control for weather, construction, and transit outages.
2. **Pair with platform-level economics.** Before tuning ride fares or incentives, link route-level toll exposure to requests, cancellations, passenger prices, driver pay, and net contribution.
3. **Refuse weak attribution.** Block causal claims whenever placebo tests or spillovers exceed the agreed tolerance.

## Limitations and takeaway

![Facility car counts cannot identify who paid a toll, which trips were ride-hails, or whether a passenger abandoned a request.](/images/portfolio-mta-causal-boundary.svg)

This audit evaluates *comparator credibility only*—it deliberately reports no causal estimate of congestion pricing's effect.

**Key takeaway.** Sometimes the most valuable senior analysis is stopping a bad causal claim before it drives a pricing mistake. Unstable windows, wide intervals, and one-bridge sensitivity show these crossings are not a reliable counterfactual on their own.

## Technical notes

**Panel construction.** Verified unique facility–days and summed into Sunday-start weeks (first and last calendar weeks are partial). Each group averages `log(1 + weekly car crossings)` equally across its facilities; event-study points subtract the `week −1` gap.

**Standard errors and code.** Both the [314-week slope script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/03-congestion-pricing-causal-impact/src/analyze_mta_comparator.py) and [104-week check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) use HAC standard errors with `26` weekly lags.
