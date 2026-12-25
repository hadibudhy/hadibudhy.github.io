---
title: "Which sales channels lead to a first order?"
date: 2026-12-21
capabilities:
  - business-intelligence
  - data-analytics
  - analytics-engineering
domains:
  - sales-revops
  - marketing-customer
tags: ["Python", "DuckDB", "Funnel analysis", "Bootstrap"]
excerpt: "Connecting Olist's lead funnel to real orders shows that paid and organic search swap the lead depending on the follow-up window and month mix."
problem: "A marketplace can sign more sellers without generating more transactions. Linking Olist's sales funnel to real orders reveals which channels actually activate—and whether budgets should move."
result: "A timely win followed by a linked sale within 30 days occurred for 1.95% of paid search leads and 1.90% of organic search leads. Adjusting for contact month reversed the ranking, leaving no clear winner."
decision: "Keep search budgets steady until cost and order coverage improve. Test onboarding support across both search channels instead."
featured: true
published: true
caseId: olist-revops
kind: flagship
codePath: tree/master/projects/olist-revops
displayOrder: -2
evidenceManifest: /data/evidence/olist-revops.json
evidenceVisuals:
  - /images/olist-conversion.png
  - /images/olist-windows.png
  - /images/olist-value.png
header:
  teaser: /images/olist-windows.png
---

## Why signed deals are not enough

In a two-sided marketplace, signing a seller creates no revenue until that seller lists products and ships a first order. If a growth team rewards sales reps solely for closing deals, it risks pouring budget into channels whose sellers never activate.

Using public records from the Brazilian marketplace **Olist**, I linked the marketing lead funnel directly to marketplace orders. I wanted to answer three questions: how many signed sellers actually connect to a recorded order, which channel activates leads most reliably under a fair time window, and whether early order values justify shifting search spend.

## How I aligned the two datasets

The [Olist marketing funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) tracks **8,000** sampled marketing-qualified leads and **842** closed wins. All 842 wins link cleanly back to a lead—yet only **380 winning sellers** appear in the separate [commerce order extract](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

Checking the timestamps explained why. The last recorded order purchase occurred on **17 October 2018**, while **17 deals** closed *after* that date. Only `20` orders appear across September and October combined, and the last order marked *delivered* was on **29 August**. Treating the other 462 sellers as inactive would mistake a missing data cutoff for poor sales quality.

To make a fair comparison, I kept leads first contacted between **January and May 2018** (excluding one win dated before contact). Every lead received exactly **30 days** to close, and every winner received an identical follow-up window ending before the late-August delivery cutoff.

| Lead outcome at 30 days after winning | Records |
|---|---:|
| No recorded win within 30 days of contact | 5,454 |
| Timely win without a qualifying linked sale | 448 |
| Timely win with a qualifying linked sale | 95 |
| All eligible leads | 5,997 |

Of 543 timely wins, **95** generated a qualifying delivered sale within 30 days—rising to **178** by day 60. Those extra `83` sellers show how easily a short tracking window can make healthy onboarding look stalled.

## Search leads close far better than social

Across the three largest named acquisition channels (`3,968` eligible leads combined), **activation per lead** measures both closing and onboarding together, while **activation per win** isolates the post-close step.

| Channel | Leads | Timely wins | Linked sellers | Linked per win |
|---|---:|---:|---:|---:|
| Organic search | 1,735 | 174 | 33 | 19.0% |
| Paid search | 1,182 | 123 | 23 | 18.7% |
| Social | 1,051 | 36 | 4 | 11.1% |

![Paid search closed 10.41% of leads and organic search closed 10.03%, while social trailed at 3.43% inside a shared 30-day window.](/images/olist-conversion.png)

Social's main drop-off happens *before* onboarding: it closes only **3.43%** of leads, roughly one-third the rate of search. With only `4` activated social sellers inside 30 days, its post-close rate is far too small to compare confidently.

## The follow-up window and month mix flip the winner

Compare **paid search** and **organic search** more closely and the apparent winner shifts twice. At 14 days, organic search leads. At 30 days, paid edges ahead (**1.95%** vs **1.90%**). By day 60, paid widens the gap to **4.06%** versus **3.17%**.

![Channel rankings depend on timing: organic search led at 14 days, paid search edged ahead at 30 days, and widened to 4.06% vs 3.17% at 60 days.](/images/olist-windows.png)

Even that 30-day lead disappears after controlling for *when* leads arrived. Weighting both channels to the same five-month contact mix flipped the ranking to **1.965%** for organic versus **1.937%** for paid—a tiny `0.028 pp` gap whose **95% bootstrap interval** (a resampling range measuring chance variation) ran from **−1.04 to +1.07 pp**. Similarly, paid led in January–March while organic led in April–May.

## Higher recorded order value still leaves budgets unsettled

Next, I measured delivered merchandise value per eligible lead in the first 30 days after winning (counting unlinked leads as zero). Paid search recorded **R$9.97** per lead versus **R$4.08** for organic—and still led (**R$7.85** vs **R$3.71**) after removing the single largest seller from each channel.

![Paid search delivered R$9.97 per lead versus R$4.08 for organic—even after removing each channel's single largest seller (R$7.85 vs R$3.71).](/images/olist-value.png)

However, just **23 paid sellers** generated that entire total. Adjusting for contact month narrowed the paid-minus-organic gap to **R$5.33 per lead**, with a 95% interval crossing zero (**−R$0.69 to +R$12.62**). Moreover, merchandise totals omit Olist's commission, ad spend, refunds, and onboarding labor.

## What this means for the business

This dataset cannot tell a VP of Growth to move ad dollars from organic to paid search, or vice versa. What it *does* reveal is a much more concrete opportunity: **241 of 297 timely search wins** had no qualifying linked order within 30 days. Before changing acquisition budgets, the team should find out how many of those sellers are missing catalog data versus stuck in onboarding.

## Recommendation

**Keep search budgets steady and treat the 241 unlinked search wins as a reconciliation and onboarding priority.**

1. **Weeks 1–2 · Revenue operations.** Reconcile unmatched sellers against CRM and order ledgers. Separate duplicate leads, broken ID links, catalog delays, and live sellers with zero orders, and verify why the two extracts end on different dates.
2. **Weeks 3–4 · Sales and finance.** Agree on one seller ID, first-order definition, delivery confirmation window, and net contribution metric. Record channel spend and support time, and audit social lead qualification separately.
3. **After validation · Seller success.** Randomize newly won search sellers (stratified by source and week) to standard onboarding versus assisted catalog setup. Size the trial around the minimum activation gain needed to pay back support costs.
4. **At the fixed readout.** Compare 30-day first qualifying orders after delivery statuses mature, plus 60-day contribution, refunds, and support hours. Expand only if incremental value beats cost inside agreed guardrails.

## Limitations and takeaway

Because the files lack commission rates, ad spend, refund ledgers, and complete late-2018 orders, this study cannot calculate platform profit or return on ad spend. Olist also allows repeat leads per business, so lead counts may exceed unique prospects.

**Key takeaway.** Checking data cutoffs and contact timing stopped a premature budget shift. Neither search channel beat the other decisively, leaving onboarding follow-through—not ad reallocation—as the highest-leverage next test.

## Technical notes

**Hypothesis review.** Late deals closing after the last recorded order reject equal follow-up in the raw join. Channel leadership flips with both observation window and contact month. Paid search's value lead survives removing the top seller, but its wide interval and missing costs leave budget reallocation unsupported.

**Data quality and uncertainty.** The full funnel includes `60` blank and `1,099` unknown origins; both remain in the overall date-eligible cohort. The full seller join links `5,044` items in `4,512` distinct orders, aggregated to seller before counting leads. Bootstrap intervals use `5,000` within-channel, within-month resamples with fixed pooled monthly weights. No post-win fields enter a lead-scoring model.

[Analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/olist-revops/PLAN.md) · [Reproduction and SQL checks](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/olist-revops) · [Aggregate results](/data/olist-revops-metrics.json)

Olist supplied the anonymized source datasets. Derived tables, charts, and adapted data are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
