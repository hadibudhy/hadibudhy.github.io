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
excerpt: "I connected Olist’s lead, deal and order records to test whether close rates identify the best source of active sellers."
problem: "A marketplace can sign more sellers without generating more transactions. I linked Olist’s sales funnel to marketplace orders to decide where to test onboarding support before moving acquisition spend."
result: "A timely win followed by a linked sale within 30 days occurred for 1.95% of paid search leads and 1.90% of organic search leads. The order of the two channels reversed after adjusting for contact month."
decision: "Keep search budgets steady pending better cost and order coverage data. Test onboarding across both search channels."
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

## Start by finding the missing sellers

The [Olist marketing funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) contains 8,000 sampled marketing-qualified leads and 842 recorded wins. All 842 wins match a lead. Only **380 winning sellers** match an item in the separate [commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

The two clocks disagree. The last recorded purchase was on 17 October 2018, yet 17 deals closed after that date. Only 20 orders appear in September and October combined. The last purchase marked delivered was on 29 August. Treating the other 462 sellers as inactive would confuse missing coverage with poor performance.

I kept leads first contacted from January through May 2018. I excluded one win dated before contact. I counted the contact date as day zero and allowed 30 calendar days to win and then the same follow-up window for each winner. Even the 60-day comparison ends before the late-August cutoff.

| Lead outcome at 30 days after winning | Records |
|---|---:|
| No recorded win within 30 days of contact | 5,454 |
| Timely win without a qualifying linked sale | 448 |
| Timely win with a qualifying linked sale | 95 |
| All eligible leads | 5,997 |

Of 543 timely wins, 95 linked to a qualifying sale within 30 days. By day 60 the number rose to 178. The extra 83 show how a short measurement window can change a team’s assessment of onboarding.

## Where does the funnel narrow?

I compared the three largest named sources by lead volume. Together they supplied 3,968 eligible leads. A qualifying sale is an order placed after the win and eventually marked delivered. Activation per lead measures both closing and the next step. Activation per win isolates the post-close stage descriptively.

| Channel | Leads | Timely wins | Linked sellers | Linked per win |
|---|---:|---:|---:|---:|
| Organic search | 1,735 | 174 | 33 | 19.0% |
| Paid search | 1,182 | 123 | 23 | 18.7% |
| Social | 1,051 | 36 | 4 | 11.1% |

![Paid and organic search closed 10.41% and 10.03% of leads. Social closed 3.43%. All three rates use a common 30-day window.](/images/olist-conversion.png)

For social, start by auditing qualification and contact practices. The closing gap appears before sellers reach onboarding. Only four social wins have a qualifying sale in the next 30 days, so the post-close comparison is especially uncertain. Lead intent, campaign targeting and data coverage may differ across channels.

## The follow-up window changes the leader

![Organic search led at 14 days. Paid search edged ahead at 30 days and reached 4.06% at 60 days, versus 3.17% for organic search.](/images/olist-windows.png)

At 30 days, I weighted each channel to the same five-month contact mix. Organic search moved to **1.965%** and paid search to **1.937%**. The adjusted organic-minus-paid difference was 0.028 percentage points. Its 95% bootstrap interval spanned **−1.04 to +1.07 points**.

Splitting the sample tells a similar story. Paid search led on observed activation among January–March leads, while organic led among April–May leads. The evidence cannot reliably rank the two sources. Similar estimates also do not prove the channels are equivalent.

## Higher item value does not settle the budget

I summed each seller’s own delivered item prices in the first 30 days after winning. I divided that total by all eligible leads from the source. A lead without a linked item contributes zero to this recorded total. Actual sales outside the extract remain unknown.

![Recorded item value per lead was R$9.97 for paid search and R$4.08 for organic. Excluding the largest seller’s value from each source left R$7.85 and R$3.71 respectively.](/images/olist-value.png)

Paid search still led in both contact periods and when I included all order statuses. Yet only 23 paid sellers supplied the delivered value. The month-adjusted paid-minus-organic gap was R$5.33 per lead, with a 95% interval from **−R$0.69 to +R$12.62**.

These are merchandise amounts. There is no commission schedule, channel spend, refund ledger or onboarding cost. We cannot calculate platform revenue, contribution or return on advertising spend from these files.

## Recommendation

**Keep both search channels in the pilot.** Of their 297 timely wins, 241 had no qualifying linked sale at 30 days. This is a reconciliation queue. It is too early to call these sellers lost.

1. **Weeks 1–2 · Revenue operations.** Check unmatched sellers against CRM and order records. Separate duplicate leads, missing links, catalog delays and live sellers without orders. Verify why the two extracts end at different times.
2. **Weeks 3–4 · Sales and finance.** Agree on seller identity, the first eligible order, a delivery confirmation window and net contribution. Record channel cost and support time. Audit social lead qualification separately.
3. **After validation · Seller success.** Randomize newly won sellers within source and week to usual onboarding or an assisted catalog setup. Size the test using a verified activation baseline and the minimum gain needed to cover support costs.
4. **At the fixed readout.** Compare first qualifying order within 30 days per assigned seller after delivery statuses mature. Check 60-day contribution, cancellations, refunds and support hours. Expand only if the gain covers incremental cost without breaching agreed guardrails.

This trial tests onboarding. An acquisition budget decision would require a separate incremental channel test. Neither intervention has been run.

## Technical notes

**Hypothesis review.** The late wins reject equal follow-up in the unrestricted join. Channel leadership changes with the window and month mix. The observed paid-search value advantage passes the largest-seller sensitivity check, but its uncertainty and unmeasured costs leave a budget shift unsupported.

**Data quality.** The full funnel has 60 blank and 1,099 explicitly unknown origins. Both stay in the overall cohort when date-eligible. Olist notes that sellers can submit multiple leads. I count lead IDs and avoid claiming unique prospects. The full seller join links 5,044 items in 4,512 distinct orders. I aggregate seller-specific items before counting leads. No payment, freight or declared revenue fields enter the value calculation.

**Uncertainty.** I resampled lead records 5,000 times within each channel and month, keeping the pooled monthly weights fixed. The intervals are descriptive. Repeated businesses, incomplete linkage and unobserved targeting can introduce uncertainty beyond this calculation. Features recorded only after a win cannot inform a lead scoring model.

[Analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/olist-revops/PLAN.md) · [Reproduction and SQL checks](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/olist-revops) · [Aggregate results](/data/olist-revops-metrics.json)

Olist supplied the anonymized source datasets. This study combines and transforms the two releases. Derived tables, charts and adapted data are shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
