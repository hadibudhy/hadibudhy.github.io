---
title: "How concentrated are retail sales?"
date: 2026-08-15
categories: [customer growth]
tags: ["Python","pandas","Customer segmentation"]
excerpt: "The top 10% of identified buyers generated 61.4% of eligible sales. Buyers ranked in the first six months accounted for 45.6% of sales in the next six."
problem: "Should an account team focus on the biggest buyers? A ranking based on the whole year can exaggerate how useful that list would have been six months earlier."
result: "The top 10% of identified buyers generated 61.4% of eligible sales. Buyers ranked in the first six months accounted for 45.6% of sales in the next six."
featured: false
kind: completed
artifactLabel: Business intelligence
codePath: blob/master/scripts/generate_chart_replacements.py
published: true
caseId: customer-retention
primaryTrack: product-analytics
secondaryTracks: [analytics-engineering]
displayOrder: 5
evidenceManifest: /data/evidence/customer-retention.json
evidenceVisuals:
  - /images/retail-growth-patterns.png
  - /images/retail-customer-concentration.png
  - /images/retail-market-opportunity.png
  - /images/portfolio-retail-cleaning.svg
header:
  teaser: /images/retail-growth-patterns.png
---

## Can the first six months identify future buyers?

I ranked 2,718 customers by eligible sales from December 2010 through May 2011. I froze the top 272 before examining June through November. That puts the account team in the position it would have faced at the end of May.

| Window | Buyers in the fixed group who purchased | Share of window sales |
|---|---:|---:|
| Dec 2010 – May 2011 | 272 | 57.1% |
| Jun – Nov 2011 | 256 | 45.6% |

The same group still accounted for nearly half of later sales. The **11.4 percentage point decline**, calculated before rounding, could reflect new buyers, seasonality or unusually large initial orders. The later denominator includes all 3,471 eligible buyers, even those absent from the first period. This is a historical check on targeting, not the effect of contacting anyone.

## Where the money was recorded

The [UCI Online Retail workbook](https://archive.ics.uci.edu/dataset/352/online%2Bretail) covers 1 December 2010 through 9 December 2011. Across the entire file, 4,338 identified buyers placed 18,532 eligible orders worth **£8.91 million**.

![Ranked on the full period, the top 1%, 5%, 10% and 20% of buyers generated 32.0%, 50.4%, 61.4% and 74.6% of sales.](/images/retail-customer-concentration.png)

Of these customers, 2,845 had at least two distinct invoices. They generated 93.1% of eligible sales. Repeat ordering within one window gives no fixed follow-up time for measuring retention.

![Sales peaked at £1.16 million in November 2011. The following December contains only nine days.](/images/retail-growth-patterns.png)

The [interactive chart on the homepage](/) uses the 12 complete months. November had 2,657 eligible orders from 1,664 buyers. The [monthly data](/data/retail-monthly.json) counts each customer once per month.

![The UK accounted for £7.31 million, or 82% of eligible sales. The next largest markets were the Netherlands, Ireland, Germany and France.](/images/retail-market-opportunity.png)

## Recommendation

Review margin, support cost and service dependencies for the first-period leaders before offering discounts. If their contribution warrants outreach, randomize eligible accounts into outreach and holdout groups. After a full buying cycle, compare contribution per assigned account after discount and service costs. Stop if margin erodes or complaints rise.

## Technical notes

![Of 541,909 invoice lines, 135,080 lacked customer IDs. After all filters, 397,884 lines remained for 4,338 customers.](/images/portfolio-retail-cleaning.svg)

I excluded cancellation invoices, nonpositive prices and quantities, and missing IDs. These flags overlap. I multiplied quantity by unit price on each remaining line. The result excludes returns and cannot measure net receipts or profit. I kept repeated lines because there is no reliable line identifier.

The [full-period checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/docs/supporting-case-validation.md) verify the workbook hash and totals. Run [the time split](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) with `python scripts/recheck_sources.py retail`. Each top group rounds its size up to a whole customer.
