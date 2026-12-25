---
title: "Did ad assignment increase conversion?"
date: 2026-08-29
capabilities:
  - data-analytics
domains:
  - marketing-customer
  - product-growth
tags: ["Python","SQL","Experiment design"]
excerpt: "Across nearly 14 million randomized users, ads produced 115 extra conversions per 100,000 assignments—still not enough to justify spend without margin math."
problem: "Before expanding paid advertising, a growth team needs to know two things: how many *extra* conversions ads truly caused, and whether that lift covers the cost of buying impressions."
result: "In the Criteo randomized benchmark (13.98M users), ad assignment generated 115 extra conversions per 100,000 users (95% CI: 108 to 122)—a real lift that still needs a break-even cost check."
decision: "Set a conservative break-even spend threshold using contribution per conversion, and run a fresh holdout with current cost data before expanding budgets."
featured: true
kind: flagship
codePath: tree/master/projects/growth-analytics/01-campaign-incrementality
published: true
caseId: experiment-metrics
displayOrder: 4
evidenceManifest: /data/evidence/experiment-metrics.json
evidenceVisuals:
  - /images/growth-criteo-itt.png
  - /images/portfolio-campaign-economics.svg
  - /images/portfolio-campaign-f0.svg
---

## Why "clicks and exposed users" fool ad teams

Measuring ad performance by looking only at users who *saw* an ad mixes ad impact with reachability—active, likely-to-buy users see more ads in the first place. A fair budget decision requires a **randomized holdout**, comparing *everyone assigned* to ads against *everyone kept in control* (**intention-to-treat**).

Using the **Criteo uplift benchmark** (**13,979,592** randomized records, zero control users exposed), I asked three practical questions: how many incremental conversions did ads truly drive, why can't we treat "exposed-only" rates or extra visits as ROI, and how big must the *next* live test be?

## Counting everyone assigned isolates the true lift

Only **428,212 of 11,882,655** assigned users actually recorded an ad exposure—and they converted at an eye-popping **5.38%**. Because exposure occurs *after* randomization, that huge rate reflects who could be reached rather than what the ad caused. Keeping *every* user in their assigned arm gives the unbiased estimate:

| Assignment | Users | Conversions | Rate |
|---|---:|---:|---:|
| Control | 2,096,937 | 4,063 | 0.194% |
| Advertising | 11,882,655 | 36,711 | 0.309% |

The difference is **+0.115 percentage points**—roughly **115 extra conversions per 100,000 assignments** (95% CI: **108 to 122**).

![Keeping every user in their assigned group shows ad assignment raised conversion by +0.115 percentage points (95% CI: +0.108 to +0.122).](/images/growth-criteo-itt.png)

## More visits and one standout segment do not settle the budget

Ad assignment also lifted site visits from **3.82% to 4.85%** (**+1.034 pp**, 95% CI: `1.006` to `1.063 pp`)—about **1,034 extra visits per 100,000 assignments**. However, dividing extra conversions by extra visits does *not* prove what share of visits caused a purchase; both metrics move together from the same assignment.

![Per 100,000 users assigned, ads lifted visits by 1.034 percentage points (~1,034 extra visits) alongside ~115 extra conversions—separate outcomes, not a causal chain.](/images/portfolio-campaign-economics.svg)

Splitting the anonymized feature `f0` into four roughly equal bands (`3.28M–3.71M` users each, keeping ties together) shows lift varied sharply—from **`0.010 pp`** to **`0.386 pp`** in the second band. Yet because `f0` has no business label and was checked *after* seeing the data, it is a caution against cherry-picking winners, not a targeting rule.

![Lift varied nearly 40-fold across four bands of the unlabeled feature f0 (0.010 to 0.386 pp)—an exploratory pattern that must not drive targeting without a clear definition and fresh test.](/images/portfolio-campaign-f0.svg)

## What this means for growth budgets

A statistically significant lift is **not** automatically profitable. Using the conservative *lower* confidence bound (**108 extra conversions per 100,000 assignments**), a campaign only breaks even if `108 × profit per conversion` exceeds the total cost of reaching those `100,000` users. For example, at `$50` contribution per conversion, spend must stay below `$5,400` per `100,000` assigned users (try your own numbers in the scenario tool above).

## Recommendation

**Do not expand spend off historical benchmarks alone. Run a fresh holdout sized to today's costs and conversion baseline.**

1. **Lock economics first.** Have growth and finance agree on the conversion window, contribution per conversion, minimum profitable lift, and stopping rule *before* launch.
2. **Size the test honestly.** At the `0.194%` control rate (`80%` power, two-sided `5%` alpha, `50/50` split), detecting the full `0.1152 pp` lift takes **59,326 total users** (`29,663`/arm)—while detecting *half* that lift (`0.0576 pp`) takes **210,178 users** (`105,089`/arm), over **3.5×** as much traffic:

| Difference to detect | Users per arm | Users in total |
|---|---:|---:|
| Full benchmark difference, 0.1152 points | 29,663 | 59,326 |
| Half the difference, 0.0576 points | 105,089 | 210,178 |

3. **Gate expansion on net profit.** Scale only if the lower bound on incremental contribution beats incremental spend, with complaints, frequency, and retention inside agreed guardrails.

## Limitations and takeaway

The Criteo benchmark pools historical anonymized tests without media prices, product margins, or modern privacy rules. Household-level repeat exposures, attrition, or early stopping require larger samples than the simple independent-user formula.

**Key takeaway.** Evaluating *assigned* users (not just exposed users) uncovered a real `+115` conversions per `100,000`—yet turning lift into profit still requires pairing the conservative lower bound with actual margin and ad spend.

## Technical notes

**Formulas and checks.** Normal-approximation intervals use unrounded proportions and `SE = sqrt(p1(1−p1)/n1 + p0(1−p0)/n0)`; sample sizes use pooled null / unpooled alternative variances rounded up per arm. See the [streaming analysis](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/01-campaign-incrementality/src/analyze.py), [SQL verification](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/01-campaign-incrementality/sql/criteo_itt.sql), and [unit checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/tests/test_published_results.py).
