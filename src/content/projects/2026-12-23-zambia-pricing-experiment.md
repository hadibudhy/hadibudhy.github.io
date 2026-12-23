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
excerpt: "An experimental pricing analysis of 160 Zambian households separates causal discount effects from gift-subsidized prices and biased stated willingness to pay."
problem: "A pricing team considering a subsidy or discount needs to know how purchase uptake responds across randomized price points—and whether a small 160-household study or stated willingness-to-pay survey justifies setting a retail price."
result: "Assigned discounts raised household uptake from 30.0% (12/40 at 150 ZMW net) to 97.5% (39/40 at 0 ZMW net; +67.5 pp, 95% CI +48.9 to +79.6 pp), while naive stated willingness to pay overstated uptake by up to +30.4 pp."
decision: "Do not set a retail price from these four subsidized offers; run a four-arm operational pricing trial (~392 households per arm) tracking uncancelled paid orders, unit margin, and subsidy cost."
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

## Randomized discounts lifted uptake across four discrete offers

Using **Phase 2** (`n = 160` unique households in Lusaka, Zambia) as the primary experiment, households were randomized unevenly across four discount offers off a **250 ZMW** list price (`40`, `39`, `41`, and `40` households). Every participant also received a **50 ZMW** study gift, so net out-of-pocket `effective_price` equaled `250 × (1 − discount) − 50`: **150 ZMW** (`20% off`), **100 ZMW** (`40% off`), **50 ZMW** (`60% off`), and **0 ZMW** (`80% off`, where the gift covered the full `50 ZMW` discounted price, leaving only the foregone-gift opportunity cost).

Purchase uptake rose monotonically across all four arms, supporting **H1** (Cochran-Armitage trend $z = 6.87$, $p = 6.5 \times 10^{-12}$): **30.0%** (`12/40`, 95% Wilson CI `18.1%–45.4%`) at `20% off`, **46.2%** (`18/39`, `31.6%–61.4%`) at `40% off`, **78.0%** (`32/41`, `63.3%–88.0%`) at `60% off`, and **97.5%** (`39/40`, `87.1%–99.6%`) at `80% off`. Moving from `20%` to `80%` off lifted uptake by **+67.5 pp** (Newcombe-Wilson 95% CI `+48.9` to `+79.6 pp`). Adjusting for community and a minor baseline wealth imbalance left arm rates virtually unchanged (`30.3%`, `46.1%`, `77.9%`, `97.5%`). Because only four subsidized points were observed, these comparisons do not identify a smooth commercial demand curve.

![Discrete randomized purchase uptake across the four Phase 2 offers (12/40, 18/39, 32/41, 39/40) with 95% Wilson intervals and Newcombe-Wilson pairwise differences.](/images/zambia-pricing-uptake.png)

## Stated willingness to pay overstated intermediate uptake

Evaluating `stated_wtp` separately supports **H2**: stated responses systematically overstate realized purchases and suffer from missing-not-at-random selection. All **11 missing `stated_wtp` entries** occurred among buyers (`11/101` buyers vs `0/59` non-buyers; Fisher exact $p = 0.0074$). Meanwhile, **23 non-buyers** stated a `stated_wtp` equal to the exact effective price they just declined, and **4 non-buyers** stated a value strictly *above* the price they declined (`0` buyers stated below their paid price; `2` respondents stated `300 ZMW`, above the `250 ZMW` list price).

Dropping the `11` missing buyers and scoring `stated_wtp >= price` overstates uptake by **+9.6 pp** at `150 ZMW` (`39.6%` vs `30.0%`), **+30.4 pp** at `100 ZMW` (`76.5%` vs `46.2%`), and **+21.3 pp** at `50 ZMW` (`99.3%` vs `78.0%`). Even under sensitivity bounds treating missing buyers as bounded at their paid price and boundary non-buyers as strictly below their rejected offer (`70.0%–78.1%` at `100 ZMW`), stated willingness to pay stays far above observed randomized uptake.

![Comparison of observed randomized uptake against complete-case stated willingness to pay and sensitivity bounds (left) plus audit of missing and inconsistent non-buyer responses (right).](/images/zambia-pricing-stated-vs-observed.png)

## Community subgroups are underpowered and Phase 1 is context only

Splitting Phase 2 by community (`George`, `n = 80`; `Matero`, `n = 80`) leaves only `19–21` households per arm-community cell. Uptake appeared higher in George at `40% off` (`11/19 = 57.9%` vs `7/20 = 35.0%` in Matero) and slightly lower at `20% off` (`5/20 = 25.0%` vs `7/20 = 35.0%`), with overlapping 95% Wilson intervals in every arm and a null logistic interaction (`p = 0.87`), leaving **H3** inconclusive.

**Phase 1** (`n = 60` households) tested `25%`, `50%`, and `75%` discounts across a three-product choice set (`Kalingalinga` 32 purchases, `Happy Tap` 4, `SATO Tap` 4, non-purchase 20) and showed a consistent directional gradient (`2/11 = 18.2%`, `15/22 = 68.2%`, `23/27 = 85.2%`; trend $p = 0.00016$), supporting **H4** as directional context only—it cannot be pooled with Phase 2.

![Exploratory George vs Matero purchase uptake by discount arm with overlapping Wilson intervals (left) and separate Phase 1 three-product choice context (right).](/images/zambia-pricing-subgroups-context.png)

## Recommendation

**Do not set a retail price from this study; instead, commission an ungifted multi-arm operational pricing trial.**

1. **Trial design & sample size.** Test candidate retail prices/subsidies without a cash participation gift. Using a two-proportion design (`alpha = 0.05`, `80%` power) for a **10 pp minimum useful effect** around a `45%–55%` uptake baseline requires **392 households per arm** (`1,568` across four arms), with one pre-registered interim check at 50% enrollment.
2. **Required operational telemetry.** Record the exact quoted offer, household eligibility, timestamped payment/checkout completion, 30-day cancellations or returns, unit fulfillment cost, and gross contribution net of subsidy.
3. **Stopping rules & guardrails.** Stop any arm early if unit contribution net of subsidy breaches the budget floor or 30-day cancellation/default exceeds **10%**. Because this dataset observes only single-point household uptake, do not extrapolate revenue, margin, retention, or sustained handwashing use without live operational follow-up.

## Technical notes

**Source & attribution.** Open CC BY 4.0 datasets from [LSHTM Data Compass (eprint 5121)](https://datacompass.lshtm.ac.uk/id/eprint/5121/) accompanying [the PLOS Water study](https://journals.plos.org/water/article?id=10.1371/journal.pwat.0000583). Pinned hashes verified unchanged: `zambia-phase2.csv` (`160` rows, SHA-256 `86ed0fab...756a68c28`) and `zambia-phase1.csv` (`60` rows, SHA-256 `58da180f...7f89280f`).

**Verification & missingness.** Phase 2 contains `160` unique `hhid` values and exact arm counts (`40`, `39`, `41`, `40`), with minor baseline missingness in `employment` (`1`), `floor` (`1`), `roof` (`2`), and `stated_wtp` (`11`). All arm counts, rates, `stated_wtp` inconsistency flags, community cells, and Phase 1 figures were independently verified in DuckDB SQL (`check.sql` / `check.py`).

[Analysis protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/zambia-pricing-experiment/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/zambia-pricing-experiment) · [All aggregate results](/data/zambia-pricing-metrics.json)
