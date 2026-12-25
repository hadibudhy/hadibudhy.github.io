---
title: "Does machine learning beat a simple call list?"
date: 2026-12-25
capabilities:
  - data-science
  - data-analytics
  - business-intelligence
domains:
  - sales-revops
  - marketing-customer
tags: ["Python", "DuckDB", "Walk-forward backtest", "Campaign targeting"]
excerpt: "Across 41,188 bank calls, a 3-field rule beats ML over 19 future months."
problem: "A bank team made 41,188 outbound calls for 4,640 term-deposit subscriptions (11.27%). With fixed monthly dial capacity, does machine learning beat a simple 3-field contact rule?"
result: "Across 19 future months (2009–2010), a 3-field rule beat pre-dial HGB (+0.0137 within-month AUC) and macro HGB (+0.0315). Its monthly Top-20% queue captured 30.08% of subscriptions versus 27.33% for macro HGB."
decision: "Do not deploy a macro-aware ML model. Use the 3-field rule with a 3-call attempt cap. Run a randomized holdout test to measure net deposit margin per agent hour."
featured: true
published: true
caseId: bank-telemarketing-targeting
kind: flagship
codePath: tree/master/projects/bank-telemarketing-targeting
displayOrder: -6
evidenceManifest: /data/evidence/bank-telemarketing-targeting.json
evidenceVisuals:
  - /images/bank-telemarketing-regime.png
  - /images/bank-telemarketing-simpson-leakage.png
  - /images/bank-telemarketing-walkforward.png
header:
  teaser: /images/bank-telemarketing-regime.png
---

## Why the call list matters

Outbound sales teams run on limited agent hours. Every call spent on an unlikely prospect takes a slot away from a warmer lead. A bank selling term deposits placed **41,188** outbound calls across 26 active months and won **4,640** subscriptions (**11.27%**).

Before building a complex model, the team needed answers to three questions. First, can historical conversion scores predict future months when interest rates shift? Second, do repeat calls actually hurt conversion? Third, does a simple contact rule beat a machine learning model on next month's call list?

## How I tested the call list

I first reconstructed the missing calendar years from month order (`2008-05` to `2010-11`). I then compared standard **random 5-fold cross-validation** (which mixes past and future calls) against an **expanding walk-forward test** across 19 future months (`2009-01` to `2010-11`). In the walk-forward test, each model trained only on earlier months before scoring the next month.

I compared a smoothed **3-field contact rule** (prior outcome, age band, and phone type) against five machine learning models. To measure ranking skill, I used **within-month ROC-AUC** (`0.5` equals random guessing, `1.0` equals perfect ordering).

## A major economic shift broke random testing

The bank's campaign changed sharply between 2008 and 2010. In **2008**, the bank placed **27,690** calls (**67.23%** of the file) at an average **4.82%** Euribor rate. Only **0.13%** of those calls followed a prior success, and **4.84%** converted. In **2010**, the bank placed **2,058** calls at a **0.81%** Euribor rate. Prior successes jumped to **31.49%**, and **52.14%** converted.

That regime shift broke standard evaluation. On random 5-fold cross-validation, a pre-call model with economic indicators (`macro HGB`) scored **0.8018** AUC. On the 19 future months of the walk-forward test, its pooled AUC fell to **0.6013**. That **−0.2005** collapse shows why random splits overestimate real-world performance during economic change.

![Conversion surged from 4.8% in 2008 to 52.1% in 2010 as call volume shrank, interest rates fell, and prior-success leads grew from 0.1% to 31.5%.](/images/bank-telemarketing-regime.png)

## Repeat-call fatigue is partly a calendar illusion

Next, I examined whether dialing a prospect multiple times hurts conversion. Across all years combined, conversion fell from **13.04%** at `1` call to **5.49%** at `6+` calls (**−7.55 pp**). That combined drop looks like clear call fatigue, but it hides **Simpson's paradox** (a trend that shifts once you split the data into groups).

Of all `3,385` calls in the `6+` band, **81.15%** occurred during the low-converting 2008 campaign. Inside **2008** alone, conversion stayed flat from `1` call (**4.89%**) to `6+` calls (**4.37%**, a **−0.52 pp** gap). Real fatigue appeared inside **2009** (**21.63%** to **7.80%**, **−13.83 pp**) and **2010** (**52.53%** to **34.43%**, **−18.10 pp**). Also, `campaign` counts climb until a prospect answers yes or declines, so call count reflects outcome censoring rather than a pure pre-dial input.

![Pooled repeat-call fatigue mixes two different years. Inside 2008 rates stayed nearly flat, while 2009 and 2010 dropped sharply (left). Random cross-validation hid macro failure and call-duration leakage (right).](/images/bank-telemarketing-simpson-leakage.png)

## A 3-field contact rule beat every pre-dial model

Finally, I evaluated every model on **13,498** future calls across `2009-01` to `2010-11` (`3,301` subscriptions, **24.46%** actual conversion). In a live sales room, agents pick the top slice of *each month's* list, so monthly ranking matters most.

| Model (`2009–2010` walk-forward) | Pooled AUC | Within-Mo AUC | Mean Pred vs Actual (`24.46%`) | Top-20% Cap |
|---|---:|---:|---:|---:|
| **3-field rule** (`poutcome × age × contact`) | **0.7117** | **0.6179** | 12.19% (−12.27 pp) | **30.08%** |
| Pre-dial Logistic (no macro) | 0.7094 | 0.6062 | 13.41% (−11.05 pp) | 29.08% |
| Pre-dial HGB (no macro) | 0.7093 | 0.6042 | 13.82% (−10.63 pp) | 29.17% |
| Pre-dial + `campaign` HGB* | 0.7163 | 0.6121 | 13.81% (−10.64 pp) | 29.90% |
| Macro + client HGB | 0.6013 | 0.5864 | 34.96% (+10.51 pp) | 27.33% |
| Leaky HGB (+ `duration`)* | 0.7624 | 0.8048 | 33.74% (+9.28 pp) | 38.84% |

*\*Diagnostic only. `campaign` accumulates during the campaign. `duration` is unknown before dialing and lifts random CV to **0.9485** AUC.*

The **3-field rule** beat **Macro + client HGB** by **+0.0315** within-month AUC (95% CI `+0.0151` to `+0.0447`). Its monthly Top-20% queue (`2,700` calls across 19 months) captured **30.08%** of subscriptions (**36.78%** precision). That beat macro HGB (**27.33%**) by **+2.76 pp** (95% CI `+2.07` to `+4.59 pp`). It also beat **Pre-dial HGB** by **+0.0137** within-month AUC (95% CI `+0.0018` to `+0.0244`) and **+0.91 pp** Top-20% capture (95% CI `+0.42` to `+2.52 pp`).

Removing the `12` exact duplicate rows left the ranking unchanged (`0.6180` vs `0.5836` within-month AUC).

![The 3-field rule beat every pre-dial model on within-month ranking (left) and captured 30.1% of subscriptions in the Top-20% monthly queue (right).](/images/bank-telemarketing-walkforward.png)

## What this means for the business

Complex models can hurt sales teams when markets shift. The macro model looked impressive in testing, yet ranked worse than a simple lookup table in production months. Every pre-dial model also missed actual `24.46%` conversion by more than **10 pp**. Client models underpredicted by **10.6 to 12.3 pp**. Macro HGB overpredicted by **+10.5 pp**.

Sales leaders should use historical rates to *rank* prospects, not to *forecast* deposit revenue across changing interest rates.

## Recommendation

**Do not deploy a macro-aware ML model. Use the 3-field contact rule with a 3-attempt cap and test it in a holdout pilot.**

1. **Deploy the simple call list.** Rank monthly prospects by smoothed `poutcome × age_band × contact` rates. Use rank deciles, not raw probabilities, to set dial quotas.
2. **Cap repeat attempts.** Limit outbound outreach to **3** attempts per prospect inside each campaign window. This protects agent time in high-intent segments.
3. **Run a randomized holdout test.** Assign eligible prospects randomly to control or the 3-field rule. Measure **subscriptions per 1,000 calls** and **net deposit margin per agent hour**.
4. **Meet sample-size and stop rules.** Use `alpha = 0.05` and `80%` power. Collect **3,351** calls per arm to detect a **+3.0 pp** lift. Collect **8,158** calls per arm to detect a **+1.0 pp** opt-out rise. Stop the pilot if opt-outs exceed baseline by `1.0 pp`.

## Limitations and takeaway

Call logs omit agent costs, deposit balances, opt-out rates, and uncalled prospects. This study therefore cannot estimate net deposit profit or causal lift without a live holdout test.

**Key takeaway.** A model that shines on random cross-validation can fail in real future months. Across 19 shifting months, a 3-field rule beat gradient boosting and avoided leakage. Sales teams can inspect every rule directly.

## Technical notes

**Data audit and hypothesis review.** The raw file holds `41,188` calls, `12` exact duplicates, `39,673` `pdays = 999` sentinel values, and `4` calls with `duration = 0` (`0` subscriptions). **H1** (random CV overstates macro HGB by `>= +0.10` AUC): supported (`−0.2005`). **H2** (repeat-call drop `< 1.0 pp` in 2008, `> 10.0 pp` in 2009–2010): supported. **H3** (3-field rule beats pre-dial and macro HGB in walk-forward ranking): supported. **H4** (calibration drift `>= 5.0 pp`): supported (`> 10 pp` across pre-dial models).

**Source and attribution.** The dataset is `bank-additional-full.csv` inside `bank_marketing.zip` from [Moro, Cortez & Rita (2014), UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/222/bank+marketing) (CC BY 4.0). It holds `41,188` chronological calls across `26` active months (`2008-05` to `2010-11`). The SHA-256 hash matches `e0bf5f5d...5efbeb4`.

**Verification.** DuckDB SQL (`check.sql` / `check.py`) independently reproduced raw counts, duplicates, yearly regime totals, `poutcome` counts, Simpson's paradox cells, and the walk-forward window.

[Problem-solving protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/bank-telemarketing-targeting/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/bank-telemarketing-targeting) · [All aggregate results](/data/bank-telemarketing-metrics.json)
