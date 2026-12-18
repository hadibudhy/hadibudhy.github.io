---
title: "Did ad assignment increase conversion?"
date: 2026-08-29
categories: [growth analytics]
tags: ["Python","SQL","Experiment design"]
excerpt: "The Criteo benchmark showed an estimated 115 extra conversions per 100,000 assignments. The 95% interval was 108 to 122."
problem: "Should a growth team expand paid advertising? I compared users assigned to advertising with a randomized holdout, then tested what the result could justify spending."
result: "The Criteo benchmark showed an estimated 115 extra conversions per 100,000 assignments. The 95% interval was 108 to 122."
decision: "Set a break-even threshold before expanding the campaign."
featured: true
kind: flagship
artifactLabel: Product analytics
codePath: tree/master/projects/growth-analytics/01-campaign-incrementality
published: true
caseId: experiment-metrics
primaryTrack: experimentation-growth
secondaryTracks: [analytics-engineering, product-analytics]
displayOrder: 3
evidenceManifest: /data/evidence/experiment-metrics.json
evidenceVisuals:
  - /images/growth-criteo-itt.png
  - /images/portfolio-campaign-economics.svg
  - /images/portfolio-campaign-f0.svg
---

## Start with assignment

The [Criteo uplift benchmark](https://ailab.criteo.com/criteo-uplift-prediction-dataset/) pools and samples several randomized tests. The release has 13,979,592 records. I checked binary fields, missing values and the 85% assignment share. No control user had recorded exposure.

Only **428,212 of 11,882,655** assigned users had a recorded ad exposure. Those users converted at 5.38%. Exposure depends on events after randomization, so that rate can reflect which users were reachable. I kept every user in their assigned group to estimate the intention-to-treat difference.

| Assignment | Users | Conversions | Rate |
|---|---:|---:|---:|
| Control | 2,096,937 | 4,063 | 0.194% |
| Advertising | 11,882,655 | 36,711 | 0.309% |

![The conversion difference was +0.115 percentage points. The 95% interval spans +0.108 to +0.122 points.](/images/growth-criteo-itt.png)

## More visits do not settle the budget

![Visit rates rose from 3.82% to 4.85%, a difference of 1.034 percentage points. The 95% interval spans 1.006 to 1.063 points.](/images/portfolio-campaign-economics.svg)

For every 100,000 assignments, the benchmark difference implies about 1,034 additional visits and 115 additional conversions. Dividing one lift by the other would not identify how often an extra visit caused a conversion. Both outcomes can reflect the same assignment.

### Does one audience explain the result?

![Four bands of the anonymized feature f0 show differences of 0.038, 0.386, 0.019 and 0.010 percentage points.](/images/portfolio-campaign-f0.svg)

I used quartile cutoffs. The groups range from 3.28 to 3.71 million records because tied values stay together. The second band stands out, but this was a post-hoc comparison. The feature lacks a business definition and multiple comparisons raise the chance of a misleading winner.

## Recommendation

Run a fresh holdout before increasing spend. A conservative planning check values about 108 additional conversions per 100,000 assignments at the lower interval endpoint. The released sample cannot establish today’s campaign economics.

Growth and finance should agree on a conversion window, minimum useful lift, sample size and stopping rule before launch. At the planned review, expand only if the lower bound on incremental contribution covers extra spend. Check frequency, complaints and downstream retention. Retest any interpretable segment on fresh data.

### How many users would the next test need?

The benchmark control rate was about 0.194%. Using that rate for planning, I compared two hypothetical effect sizes for a new 50/50 test. Each calculation assumes independent users, one fixed analysis, 80% power and a two-sided 5% significance level.

| Difference to detect | Users per arm | Users in total |
|---|---:|---:|
| Full benchmark difference, 0.1152 points | 29,663 | 59,326 |
| Half the difference, 0.0576 points | 105,089 | 210,178 |

Detecting half the difference takes over three times as many users. These sizes test against zero lift. Proving a return above a positive break-even threshold requires a separate calculation. Use recent control data and a commercially meaningful threshold before committing traffic.

## Technical notes

I used the [two-proportion normal approximation](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.samplesize_proportions_2indep_onetail.html) with equal allocation. The [calculation check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/tests/test_published_results.py) uses unrounded rates, a pooled variance under the null and separate variances under the alternative. I rounded each arm up to a whole user. Repeated exposure within households, attrition and early stopping would require a revised design.

I used the difference in two proportions and an independent-user normal approximation. The standard error is the square root of the sum of each arm’s `p × (1 − p) / n`. The interval measures sampling uncertainty under that model. It excludes campaign heterogeneity and uncertainty about transfer to another audience.

The [streaming analysis](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/01-campaign-incrementality/src/analyze.py) counts conversions, visits and exposures by assignment. The [SQL calculation](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/01-campaign-incrementality/sql/criteo_itt.sql) provides a separate check of the primary difference.
