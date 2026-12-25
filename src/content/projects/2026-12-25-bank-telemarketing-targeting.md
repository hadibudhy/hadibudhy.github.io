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
excerpt: "An audit of 41,188 outbound bank calls separates regime shifts from model skill. A 3-field contact rule beats gradient boosting across 19 future months."
problem: "A bank team made 41,188 outbound calls for 4,640 term-deposit subscriptions (11.27%). Under fixed monthly dial capacity, does a machine learning model beat a simple 3-field contact rule?"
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

## Economic regime shifts create a random-CV illusion

The raw dataset holds **41,188** outbound calls and **4,640** subscriptions (**11.27%**). It includes **12** exact duplicate rows, **39,673** `pdays = 999` sentinel values, and **4** calls with `duration = 0` (**0** subscriptions). Because the file omits calendar years, I reconstructed **26** active months (`2008-05` to `2010-11`) from month order.

The campaign changed drastically between 2008 and 2010. In **2008**, the bank placed **27,690** calls (**67.23%** of total) at an average **4.82%** Euribor rate. Only **0.13%** of those calls followed a prior success, and **4.84%** converted. In **2010**, the bank placed **2,058** calls at a **0.81%** Euribor rate. The prior-success share rose to **31.49%**, and **52.14%** converted.

This shift breaks random cross-validation and supports **H1**. In 5-fold random CV, the pre-call `+macro` HGB model scored **0.8018** ROC-AUC. In a 19-month expanding walk-forward test (`2009–2010`), its pooled AUC dropped to **0.6013**. That is a **−0.2005** AUC collapse.

![Monthly outbound calls and subscription rate from 2008-05 to 2010-11 (left). Yearly conversion, prior-success share, and Euribor 3m rate (right).](/images/bank-telemarketing-regime.png)

## Repeat-contact fatigue is partly Simpson's paradox

Across all years pooled, subscription rates drop from **13.04%** at `1` call to **5.49%** at `6+` calls (**−7.55 pp**). That pooled drop mixes two different regimes. Of all `3,385` calls in the `6+` band, **81.15%** occurred during the low-converting 2008 campaign.

Separating the data by year supports **H2**. Inside **2008**, conversion stays flat between `1` call (**4.89%**) and `6+` calls (**4.37%**, a **−0.52 pp** gap). Real fatigue appears in **2009** (**21.63%** to **7.80%**, **−13.83 pp**) and **2010** (**52.53%** to **34.43%**, **−18.10 pp**). Because call count increases until a prospect says yes or declines, `campaign` also introduces outcome-dependent censoring.

![Subscription rate by campaign attempt count for all years pooled and each year separately (left). Random 5-fold CV versus 19-month walk-forward ROC-AUC (right).](/images/bank-telemarketing-simpson-leakage.png)

## A 3-field contact rule beats ML across 19 future months

To mirror production scoring, I used an expanding walk-forward test from `2009-01` to `2010-11` (`n = 13,498` calls, `3,301` subscriptions, **24.46%** actual). For each month, each model trained only on earlier months. I scored a smoothed 3-field rule (`poutcome × age_band × contact`) against five machine learning models.

The results support **H3** and **H4**:

| Model (`2009–2010` walk-forward) | Pooled AUC | Within-Mo AUC | Mean Pred vs Actual (`24.46%`) | Top-20% Cap |
|---|---:|---:|---:|---:|
| **3-field rule** (`poutcome × age × contact`) | **0.7117** | **0.6179** | 12.19% (−12.27 pp) | **30.08%** |
| Pre-dial Logistic (no macro) | 0.7094 | 0.6062 | 13.41% (−11.05 pp) | 29.08% |
| Pre-dial HGB (no macro) | 0.7093 | 0.6042 | 13.82% (−10.63 pp) | 29.17% |
| Pre-dial + `campaign` HGB* | 0.7163 | 0.6121 | 13.81% (−10.64 pp) | 29.90% |
| Macro + client HGB | 0.6013 | 0.5864 | 34.96% (+10.51 pp) | 27.33% |
| Leaky HGB (+ `duration`)* | 0.7624 | 0.8048 | 33.74% (+9.28 pp) | 38.84% |

*\*Diagnostic only. `campaign` accumulates during the campaign. `duration` is unknown before dialing and lifts random CV to **0.9485** AUC.*

The **3-field rule** beats **Macro + client HGB** by **+0.0315** within-month AUC (95% CI `+0.0151` to `+0.0447`). Its monthly Top-20% queue (`2,700` calls across 19 months) captures **30.08%** of subscriptions (**36.78%** precision). That beats macro HGB (**27.33%**) by **+2.76 pp** (95% CI `+2.07` to `+4.59 pp`). It also beats **Pre-dial HGB** by **+0.0137** within-month AUC (95% CI `+0.0018` to `+0.0244`) and **+0.91 pp** Top-20% capture (95% CI `+0.42` to `+2.52 pp`). Removing the `12` exact duplicates leaves the ranking unchanged (`0.6180` vs `0.5836` within-month AUC).

Every pre-dial model misses the actual `24.46%` conversion rate by more than **10 pp** (**H4**). Pre-dial models underpredict by **10.6 to 12.3 pp**. Macro HGB overpredicts by **+10.5 pp**. Raw probabilities cannot drive revenue forecasts across economic shifts.

![Pooled and within-month walk-forward ROC-AUC across five pre-dial models (left). Monthly Top 10%/20%/30% subscription capture and precision (right).](/images/bank-telemarketing-walkforward.png)

## Recommendation

**Do not deploy a macro-aware ML model. Use the 3-field contact rule with a 3-attempt cap and test it in a holdout pilot.**

1. **Deploy the simple call list.** Rank monthly prospects by smoothed `poutcome × age_band × contact` rates. Use rank deciles, not raw probabilities, to set dial quotas.
2. **Cap repeat attempts.** Limit outbound outreach to **3** attempts per prospect inside each campaign window. This protects agent time in high-intent segments (**H2**).
3. **Run a randomized holdout test.** Assign eligible prospects randomly to control or the 3-field rule. Measure **subscriptions per 1,000 calls** and **net deposit margin per agent hour**.
4. **Meet sample-size and stop rules.** Use `alpha = 0.05` and `80%` power. Collect **3,351** calls per arm to detect a **+3.0 pp** lift. Collect **8,158** calls per arm to detect a **+1.0 pp** opt-out rise. Stop the pilot if opt-outs exceed baseline by `1.0 pp`.

## Technical notes

**Source and attribution.** The dataset is `bank-additional-full.csv` inside `bank_marketing.zip` from [Moro, Cortez & Rita (2014), UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/222/bank+marketing) (CC BY 4.0). It holds `41,188` chronological calls across `26` active months (`2008-05` to `2010-11`). The SHA-256 hash matches `e0bf5f5d...5efbeb4`.

**Checks and evidence boundary.** DuckDB SQL (`check.sql` / `check.py`) independently reproduced raw counts, duplicates, yearly regime totals, `poutcome` counts, Simpson's paradox cells, and the walk-forward window. The call logs omit agent costs, deposit balances, opt-outs, and uncalled prospects. Thus, this study cannot estimate net deposit profit or causal lift without a live holdout test.

[Problem-solving protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/bank-telemarketing-targeting/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/bank-telemarketing-targeting) · [All aggregate results](/data/bank-telemarketing-metrics.json)
