---
title: "Which retail accounts deserve a closer look?"
date: 2026-08-15
capabilities:
  - business-intelligence
  - data-analytics
domains:
  - marketing-customer
  - finance-commercial
tags: ["Python","pandas","Customer segmentation"]
excerpt: "In a forward six-month test, ranking the top 272 buyers by past spend captured 45.6% of future sales—while ranking by order count caught 8 more returning buyers."
problem: "An account team can review only 10% of its customer base at a time. Should it pick accounts by past spend, order frequency, or most recent purchase?"
result: "At a 272-account cap, past spend captured £2.31m (45.6%) of the next six months' sales. Ranking by order count instead captured 8 more returning buyers (264 vs 256) but £190,828 less in sales."
decision: "Use past spend to prioritize revenue-risk reviews, and test any retention discount against a randomized holdout before assuming outreach creates extra sales."
featured: true
kind: flagship
codePath: blob/master/scripts/recheck_sources.py
published: true
caseId: customer-retention
displayOrder: 3
evidenceManifest: /data/evidence/customer-retention.json
evidenceVisuals:
  - /images/retail-growth-patterns.png
  - /images/retail-customer-concentration.png
  - /images/retail-market-opportunity.png
  - /images/portfolio-retail-cleaning.svg
header:
  teaser: /images/retail-growth-patterns.png
---

## Why ranking customers needs a forward test

In wholesale and online retail, a small fraction of buyers drives most revenue—so account managers naturally want a top-10% call list. Yet ranking buyers over a *full year* cheats by peeking at future orders. A manager building a list in May only has past invoices.

Using the **UCI Online Retail workbook** (**4,338** identified buyers, **18,532** orders, **£8.91M** in eligible sales across December 2010–December 2011), I tested a realistic question: if you fix a 272-account list in May 2011 using three different rules, which list performs best over the *next* six months?

## Spend captures more sales; order count catches more returners

Looking across the full year first, sales are sharply concentrated—just the **top 10% of buyers generate 61.4%** of eligible revenue (top `1%`: `32.0%`; top `20%`: `74.6%`).

![Across the full file, the top 1%, 5%, 10%, and 20% of buyers generated 32.0%, 50.4%, 61.4%, and 74.6% of eligible sales—classic heavy-tail concentration.](/images/retail-customer-concentration.png)

To remove hindsight, I froze three **272-account lists** (`10%` of the `2,718` buyers active through May 2011) and tracked their actual orders from **June through November 2011**:

| Measure | Highest spend | Most orders | Latest purchase |
|---|---:|---:|---:|
| Buyers who returned | 256 | 264 | 225 |
| Later sales | £2.31m | £2.12m | £1.18m |
| Share of later sales | 45.6% | 41.9% | 23.3% |

Spend and frequency share **182 overlapping buyers**. Choosing spend swaps 90 accounts and covers **£190,828 more sales**—while order count catches **8 more repeat buyers** (`264` vs `256`).

## Did the top buyers actually weaken? Check the denominator

At first glance, the top spenders' share *appears* to fall from **57.1%** of first-period sales to **45.6%** of later sales—an alarming `11.4 pp` drop. Checking who entered the store explains why that fear is premature.

Of **3,471** later-period buyers, **1,579 had zero eligible orders in the first six months**—generating **22.9%** of later sales. Looking *only* at buyers active in both periods, the original 272 spend leaders still generated **59.2%** of returning-buyer sales. Their relationships did not collapse; the buyer pool simply widened.

A tie-break check also confirms stability: `107` buyers tied at five orders for the last `7` frequency slots. Even picking the *highest future spenders* among those ties covers just **42.3%** of sales—still short of the spend rule's **45.6%** (with `258–264` returning buyers, still above `256`).

## Seasonality and order size tell a second operational story

Revenue tells only half the warehouse story. Across the `12` complete months shown in the [homepage chart](/), **November sales jumped 11.8%** over October—driven by **37.7% more orders** as **average order value fell 18.8%** (`£539 → £437`). Teams staffing warehouses purely off revenue growth would seriously underestimate packing volume.

![Eligible sales climbed sharply into November 2011 (£1.16M) before a partial nine-day December extract.](/images/retail-growth-patterns.png)

Geographically, the **UK** accounts for **£7.31M (82%)** of eligible sales, ahead of the Netherlands, Ireland, Germany, and France.

![The UK generated £7.31M (82% of eligible sales), dwarfing every international market led by the Netherlands, Ireland, Germany, and France.](/images/retail-market-opportunity.png)

## What this means for account teams

Matching the ranking rule to the business goal avoids wasted outreach. **Past spend** protects revenue exposure on high-value accounts; **order frequency** identifies habitual buyers who often reorder even *without* a discount. Giving discounts blindly to high-frequency buyers risks subsidizing sales that would have happened anyway.

## Recommendation

**Use the spend list to monitor account health and service risk, and test retention offers against a holdout.**

1. **Agree on the minimum worthwhile lift.** Partner with finance to define the contribution margin needed to justify outreach costs.
2. **Run a stratified holdout test.** Randomize eligible accounts inside each spend band to outreach versus no outreach over a six-month window.
3. **Evaluate net contribution.** Compare contribution per *assigned* buyer (including zero-order accounts, discounts, and support labor). Expand only if the lower confidence bound is positive and complaints stay inside limits.

## Limitations and takeaway

Invoice lines omit returns, cost of goods, marketing spend, and whether any customer received outreach. Buyers absent in the first half may have purchased before December 2010, so they cannot be labeled strictly "new."

**Key takeaway.** A forward split shows spend ranking protects `45.6%` of later sales while frequency catches `8` more returners—and checking the wider buyer pool proved the apparent `11.4 pp` loyalty drop was a denominator shift, not disappearing VIPs.

## Technical notes

![Of 541,909 invoice lines, 135,080 lacked customer IDs; after overlapping cleaning filters, 397,884 lines remained across 4,338 identified buyers.](/images/portfolio-retail-cleaning.svg)

**Cleaning and reproduction.** Excluded cancellations, non-positive prices/quantities, and missing IDs; kept repeated lines because no unique line key exists. The later window covers **£5,060,623** in eligible sales. See [full-period checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/docs/supporting-case-validation.md), [aggregate comparison data](/data/retail-account-comparison.json), and run `python scripts/recheck_sources.py retail`.
