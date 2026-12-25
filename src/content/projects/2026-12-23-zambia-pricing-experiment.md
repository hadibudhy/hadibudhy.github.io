---
title: "How strongly do randomized discounts lift uptake?"
date: 2026-12-23
capabilities:
  - data-science
  - data-analytics
domains:
  - pricing-monetization
  - public-policy
tags: ["Python", "DuckDB", "Experimental pricing"]
excerpt: "In a 160-household pricing experiment, steep discounts tripled uptake—while stated willingness-to-pay surveys overstated real buying by up to 30.4 percentage points."
problem: "A team deciding whether to discount or subsidize a durable household product (250 ZMW list price) needs to know how buyers actually respond—and whether a small pilot or survey is enough to set a retail price."
result: "Assigned discounts lifted purchase uptake from 30.0% (150 ZMW net) to 97.5% (0 ZMW net; +67.5 pp, 95% CI +48.9 to +79.6 pp). Meanwhile, stated willingness-to-pay surveys overstated real uptake by up to +30.4 pp."
decision: "Do not set a retail price from four gift-subsidized offers. Run an ungifted four-arm operational pricing trial (~392 households per arm) tracking paid orders, unit margin, and cancellations."
featured: true
published: true
caseId: zambia-pricing-experiment
kind: flagship
codePath: tree/master/projects/zambia-pricing-experiment
displayOrder: -4
evidenceManifest: /data/evidence/zambia-pricing-experiment.json
evidenceVisuals:
  - /images/zambia-pricing-uptake.png
  - /images/zambia-pricing-stated-vs-observed.png
  - /images/zambia-pricing-subgroups-context.png
header:
  teaser: /images/zambia-pricing-uptake.png
---

## Why pricing decisions need real behavior, not surveys

Setting the price of a durable household product involves an unforgiving trade-off. Price too high and households walk away; price too low and subsidy costs quickly outrun the budget. Teams often shortcut this problem by asking people what they *would* pay, or by extrapolating from a small subsidized pilot.

This case study analyzes a randomized pricing experiment for a household handwashing facility (**250 ZMW** list price) in Lusaka, Zambia. I set out to answer three questions: how strongly do randomly assigned discounts lift real purchases, how accurately do willingness-to-pay surveys match actual buying, and is this pilot large enough to guide community-level pricing or a full retail price?

## How the experiment worked

The primary analysis uses **Phase 2** (`160` unique households across two communities, George and Matero). Households were randomly assigned to one of four discount offers (`20%`, `40%`, `60%`, or `80%` off the 250 ZMW list price). Crucially, every household also received a **50 ZMW** participation gift. That meant net out-of-pocket price equaled `250 × (1 − discount) − 50`—turning the `80%` discount into **0 ZMW** out-of-pocket (giving up the gift only).

Because sample sizes are modest (`39–41` households per arm), I report **95% Wilson confidence intervals**—a range that accounts for small-sample uncertainty around percentages—and checked whether minor baseline imbalances in wealth or community changed the results. I analyzed an earlier **Phase 1** pilot (`60` households) separately because it offered three different products instead of one.

## Randomized discounts lifted uptake at every step

Real household purchases rose steadily with every discount step (Cochran-Armitage trend test $z = 6.87$, $p = 6.5 \times 10^{-12}$, meaning this pattern is extremely unlikely by chance):

- **20% off (`150 ZMW` net):** **30.0%** bought (`12/40`; 95% CI `18.1%–45.4%`)
- **40% off (`100 ZMW` net):** **46.2%** bought (`18/39`; 95% CI `31.6%–61.4%`)
- **60% off (`50 ZMW` net):** **78.0%** bought (`32/41`; 95% CI `63.3%–88.0%`)
- **80% off (`0 ZMW` net):** **97.5%** bought (`39/40`; 95% CI `87.1%–99.6%`)

Moving from the lowest discount to the highest lifted uptake by **+67.5 percentage points** (95% CI `+48.9` to `+79.6 pp`). Adjusting for community and a minor baseline wealth imbalance left the four arm rates virtually unchanged (`30.3%`, `46.1%`, `77.9%`, and `97.5%`).

![Uptake jumped from 30.0% at 150 ZMW net to 97.5% at 0 ZMW net, with wide small-sample confidence bars on intermediate offers (left) and positive pairwise contrasts (right).](/images/zambia-pricing-uptake.png)

## Surveys overstated real buying by up to 30 percentage points

What if the team had relied on the **stated willingness-to-pay** survey instead of real offers? Comparing what households *said* they would pay against what they *actually* bought exposed two serious biases.

First, missing answers were not random: all **11 missing survey entries** came from buyers (`11/101` buyers vs `0/59` non-buyers; Fisher exact $p = 0.0074$). Second, **23 non-buyers** named a willingness to pay equal to the exact price they had just turned down, and **4 non-buyers** stated an amount strictly *above* the price they declined (`0` buyers stated below their paid price; `2` respondents stated `300 ZMW`, above the `250 ZMW` list price).

Simply dropping missing entries and counting `stated_wtp >= price` wildly overstated demand at every positive price:
- At **150 ZMW**, the survey implied `39.6%` uptake versus **30.0%** observed (**+9.6 pp** overstated).
- At **100 ZMW**, the survey implied `76.5%` uptake versus **46.2%** observed (**+30.4 pp** overstated).
- At **50 ZMW**, the survey implied `99.3%` uptake versus **78.0%** observed (**+21.3 pp** overstated).

Even conservative sensitivity bounds placing missing buyers at their paid price and boundary non-buyers below their rejected offer (`70.0%–78.1%` at `100 ZMW`) remained well above real behavior.

![Stated willingness-to-pay surveys overshot real randomized uptake by up to +30.4 pp at 100 ZMW (left), driven by 27 inconsistent non-buyers and 11 missing buyers (right).](/images/zambia-pricing-stated-vs-observed.png)

## Community differences are too noisy to act on

Splitting the 160 households across **George** (`n = 80`) and **Matero** (`n = 80`) leaves only `19–21` households per price cell. Uptake appeared higher in George at `40% off` (`11/19 = 57.9%` vs `7/20 = 35.0%` in Matero) and slightly lower at `20% off` (`5/20 = 25.0%` vs `7/20 = 35.0%`), but confidence intervals overlapped in every arm and the statistical interaction test showed no clear difference ($p = 0.87$).

Meanwhile, the earlier **Phase 1** pilot (`n = 60` households) tested `25%`, `50%`, and `75%` discounts across a *three-product* choice set (`Kalingalinga`: 32 purchases, `Happy Tap`: 4, `SATO Tap`: 4, no purchase: 20). Uptake climbed similarly (`2/11 = 18.2%`, `15/22 = 68.2%`, `23/27 = 85.2%`; trend $p = 0.00016$), confirming the direction of discount sensitivity—though the different design prevents pooling Phase 1 and Phase 2 together.

![George and Matero confidence intervals overlap at every discount level because each cell holds only 19–21 households (left). Phase 1 confirms direction across three products but cannot be pooled (right).](/images/zambia-pricing-subgroups-context.png)

## What this means for the business

This pilot proves price sensitivity is real, but it cannot set a commercial retail price. Every household held a `50 ZMW` study gift, only four discrete points were observed, and the sample is far too small to compare neighborhoods. Relying on the survey curve instead would lead a team to over-forecast sales at `100 ZMW` by roughly `66%` (`76.5%` vs `46.2%`), creating costly inventory or budget misses.

## Recommendation

**Do not set a retail price from this study. Run an ungifted multi-arm operational pricing trial before committing a subsidy budget.**

1. **Size the trial properly.** Remove the cash participation gift. Using `alpha = 0.05` and `80%` power to detect a **10 pp minimum useful effect** around a `45%–55%` baseline requires **392 households per arm** (`1,568` across four arms), with one pre-registered interim check at 50% enrollment.
2. **Capture full commercial telemetry.** Log the exact quoted offer, household eligibility, timestamped payment completion, 30-day cancellations or returns, fulfillment cost, and gross contribution net of subsidy.
3. **Set clear stopping rules.** Halt any arm early if unit contribution net of subsidy breaches the budget floor or 30-day cancellation/default exceeds **10%**.

## Limitations and takeaway

Because this dataset observes only single-point uptake under a `50 ZMW` participation gift in two Lusaka communities, it cannot measure revenue, unit margin, retention, or ongoing handwashing use.

**Key takeaway.** Real randomized offers beat surveys every time: discounts drove uptake from `30%` to `98%`, while stated willingness to pay overshot real behavior by up to `30` points. Treat this small pilot as justification to fund a properly sized commercial trial—not as a finished price list.

## Technical notes

**Hypothesis review.** **H1** (monotonic randomized uptake): supported ($z = 6.87$, $p = 6.5 \times 10^{-12}$). **H2** (stated WTP overstates realized uptake): supported (overstatement at all three positive prices; buyer-only missingness, Fisher $p = 0.0074$). **H3** (community heterogeneity): inconclusive ($p = 0.87$ interaction). **H4** (Phase 1 transferability): directional context only, excluded from pooling.

**Source and attribution.** Open CC BY 4.0 datasets from [LSHTM Data Compass (eprint 5121)](https://datacompass.lshtm.ac.uk/id/eprint/5121/) accompanying [the PLOS Water study](https://journals.plos.org/water/article?id=10.1371/journal.pwat.0000583). Pinned hashes verified unchanged: `zambia-phase2.csv` (`160` rows, SHA-256 `86ed0fab...756a68c28`) and `zambia-phase1.csv` (`60` rows, SHA-256 `58da180f...7f89280f`).

**Data quality and verification.** Phase 2 contains `160` unique `hhid` values and exact arm counts (`40`, `39`, `41`, `40`), with minor baseline missingness in `employment` (`1`), `floor` (`1`), `roof` (`2`), and `stated_wtp` (`11`). All arm counts, rates, `stated_wtp` inconsistency flags, community cells, and Phase 1 figures were independently verified in DuckDB SQL (`check.sql` / `check.py`).

[Analysis protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/zambia-pricing-experiment/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/zambia-pricing-experiment) · [All aggregate results](/data/zambia-pricing-metrics.json)
