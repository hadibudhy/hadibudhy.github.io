---
title: "What changed in credit report complaints?"
date: 2026-11-07
capabilities:
  - business-intelligence
  - data-engineering
  - data-analytics
domains:
  - marketing-customer
  - operations
tags: ["Python","API aggregation","KPI monitoring"]
excerpt: "Matched nine-month windows show TransUnion complaints rose 58.0%—not the headline 89.3%—with incorrect report info driving 60.6% of the jump."
problem: "When public complaint volume spikes, which part of the queue should operations inspect first—and are headline growth rates distorted by seasonality or response coding?"
result: "Across matched January–September windows, complaints rose 58.0% (+669,000). Incorrect report information drove 60.6% of that increase, while a separate response-coding jump began eight months earlier."
decision: "Audit incorrect-information cases and July–August 2025 coding changes first, then check complaint trends per active customer account."
featured: false
published: true
kind: completed
codePath: tree/master/projects/growth-analytics/06-cfpb-complaint-monitoring
caseId: cfpb-complaint-monitoring
displayOrder: 8
evidenceManifest: /data/evidence/cfpb-complaint-monitoring.json
evidenceVisuals:
  - /images/cfpb-transunion-monthly-volume.png
  - /images/cfpb-transunion-issue-mix.png
  - /images/cfpb-transunion-response-mix.png
header:
  teaser: /images/cfpb-transunion-monthly-volume.png
---

## Why complaint spikes need careful baselines

When public consumer complaints jump sharply, operations teams risk chasing the wrong alarm. Comparing a quiet winter month against a busy autumn month exaggerates growth, and shifts in *how* staff close tickets can masquerade as changes in customer harm.

Using **3.44 million** public complaints filed against TransUnion Intermediate Holdings, Inc. in the **CFPB Consumer Complaint Database** (`January 2025–September 2026`), I separated three questions: how much did volume *really* grow on a fair comparison, which issue drove the rise, and did response coding shift separately?

## Matching calendar months cut the headline jump from 89% to 58%

Comparing the first month (`115,860` in January 2025) to the last month (`219,349` in September 2026) produces a dramatic **+89.3%** headline spike. Yet single-month endpoints are sensitive to seasonality and one-off swings. Matching the exact same nine calendar months—**January–September 2025** versus **January–September 2026**—shows volume rose **58.0%** (**+669,000** complaints), still a major surge but far cleaner to track.

Equally important, the 21-month average (`163,824` per month) conceals a **bimodal step-change** with zero overlap:
- **14 months before March 2026:** `98,710` to `163,786` complaints (median **`143,972.5`**).
- **7 months from March–September 2026:** `203,512` to `222,879` complaints (median **`213,483`**).

![Monthly volume stepped sharply from 155,043 in February 2026 to 203,512 in March, staying above 203,000 through September with zero months between the two regimes.](/images/cfpb-transunion-monthly-volume.png)

## Incorrect report information drove 60.6% of the increase

Breaking down the `+669,000` matched-period jump by submitted complaint issue points straight to one priority queue: **incorrect information on the report** contributed **60.6%** (**+405,137** complaints). All remaining categories combined added `263,863`. Note that these are *alleged* consumer issues—public tags alone cannot confirm whether a credit report actually contained an error.

![Incorrect information dominates the queue at 59.0% of all 21-month complaints, ahead of improper use (22.5%) and existing investigations (18.1%).](/images/cfpb-transunion-issue-mix.png)

## A separate coding shift began eight months before the surge

Inspecting *company responses* uncovered an independent operational shift. The share coded **"Closed with explanation"** jumped from **17.5% in June 2025** to **26.8% in July** and **67.3% in August**—eight full months *before* March 2026's volume spike. Changing internal triage templates, case mix, or coding guidance could explain that swing without reflecting any change in actual resolution quality.

Meanwhile, `100%` of records carried a timely-response flag of `"Yes"`, giving operations zero signal for prioritizing slow queues.

![Responses coded "Closed with explanation" leaped from 16.8% in early 2025 to 58.6% in January–September 2026—well before the March 2026 volume step-change.](/images/cfpb-transunion-response-mix.png)

## What this means for operations

Two separate storylines sit inside the same dataset: a genuine step-change in submitted complaints starting March 2026 (led by incorrect-information disputes), and an earlier July–August 2025 shift in how closures are labeled. Treating both as a single "quality crisis" would confuse dispute operations with internal reporting policy.

## Recommendation

**Focus operational audits on incorrect-information disputes first, and verify trends per active customer before adding staff.**

1. **Normalize by customer base.** Have operations reconcile the March 2026 jump against internal complaints *per active account* to separate growth in dispute rate from business growth.
2. **Audit the coding shift.** Pull a balanced sample of cases from before and after July–August 2025 to check whether response-label guidelines or workflow routing changed.
3. **Track downstream quality metrics.** At the next monthly review, expand staffing only if internal complaint rates, repeat contacts, resolution time, or reopen rates also worsened.

## Limitations and takeaway

The public CFPB database captures self-selected filings and contains **no active-customer denominator**, so raw counts cannot measure risk per consumer or establish confirmed credit-report errors.

**Key takeaway.** Matched calendar windows trimmed an `89%` endpoint spike down to a clearer `58%` step-change, pinpointed incorrect-information disputes (`60.6%` of growth), and isolated an earlier closure-coding shift that predated the surge by eight months.

## Technical notes

**Snapshot and reconciliation.** Analysis uses stored [monthly aggregates](/data/cfpb-complaint-monitoring-metrics.json) from the November 2026 snapshot, ending September 2026 to allow for publication lag. Every month's issue, company-response, and timeliness counts reconcile independently to its total (`3,440,308` total). No consumer narratives are used.

**Reproduction.** The [source script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/06-cfpb-complaint-monitoring/src/analyze.py) checks API index totals across queries. Because live CFPB pulls revise history, the portfolio validates against the frozen monthly counts.
