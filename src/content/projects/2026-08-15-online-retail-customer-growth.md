---
title: "Which retail accounts deserve a closer look?"
date: 2026-08-15
categories: [customer growth]
tags: ["Python","pandas","Customer segmentation"]
excerpt: "At a limit of 272 accounts, the highest spenders accounted for 45.6% of later sales. Ranking by order count instead identified eight more returning buyers."
problem: "An account team can review only a fraction of its customers. I compared three ways to choose a list, then tracked what those buyers did in the next six months."
result: "At a limit of 272 accounts, the highest spenders accounted for 45.6% of later sales. Ranking by order count instead identified eight more returning buyers."
decision: "Rank by spend to review sales exposure. Test any retention offer against a holdout."
featured: true
kind: flagship
artifactLabel: Business intelligence
codePath: blob/master/scripts/recheck_sources.py
published: true
caseId: customer-retention
primaryTrack: product-analytics
secondaryTracks: [analytics-engineering]
displayOrder: 1
evidenceManifest: /data/evidence/customer-retention.json
evidenceVisuals:
  - /images/retail-growth-patterns.png
  - /images/retail-customer-concentration.png
  - /images/retail-market-opportunity.png
  - /images/portfolio-retail-cleaning.svg
header:
  teaser: /images/retail-growth-patterns.png
---

## Does the sales concentration persist?

The top 10% of identified customers generated **61.4% of eligible sales** when ranked over the entire file. That list uses future purchases. A team choosing accounts in May could only use earlier invoices.

I ranked buyers by total spend, number of distinct invoices or most recent purchase through May 2011. I fixed the lists before looking at June through November. At the 10% limit, I compared 272 accounts per rule.

| Measure | Highest spend | Most orders | Latest purchase |
|---|---:|---:|---:|
| Buyers who returned | 256 | 264 | 225 |
| Later sales | £2.31m | £2.12m | £1.18m |
| Share of later sales | 45.6% | 41.9% | 23.3% |

Spend and frequency share 182 buyers. Choosing the spend list exchanges 90 accounts and covers **£190,828 more historical sales**. The difference describes the two lists. The file does not identify who received outreach.

### Why the fixed group’s share fell

The spend list went from 57.1% of first-period sales to 45.6% of next-period sales. That looks like weakening customer relationships until we check the denominator.

Of 3,471 later buyers, 1,579 had no eligible purchase in the first period. They accounted for 22.9% of later sales. Among buyers who appeared in both periods, the original spend list still accounted for **59.2% of that group’s later sales**. Buyers absent from the first period may have shopped before the file begins, so I cannot classify them as new customers.

### Could the tie rule reverse the choice?

At the frequency cutoff, 107 buyers had five orders and only seven places remained. I broke ties by ascending customer ID. Even selecting the highest later spenders among those tied would cover only 42.3% of sales, below the spend rule’s 45.6%. Depending on which seven were chosen, 258–264 buyers returned, still above 256. These are sensitivity bounds, not usable predictions.

## Where the money was recorded

The [UCI Online Retail workbook](https://archive.ics.uci.edu/dataset/352/online%2Bretail) covers 1 December 2010 through 9 December 2011. Across the entire file, 4,338 identified buyers placed 18,532 eligible orders worth **£8.91 million**.

![Ranked on the full period, the top 1%, 5%, 10% and 20% of buyers generated 32.0%, 50.4%, 61.4% and 74.6% of sales.](/images/retail-customer-concentration.png)

Of these customers, 2,845 had at least two distinct invoices. They generated 93.1% of eligible sales. Repeat ordering within one window gives no fixed follow-up time for measuring retention.

![Sales peaked at £1.16 million in November 2011. The following December contains only nine days.](/images/retail-growth-patterns.png)

The [interactive chart on the homepage](/) uses the 12 complete months. November sales rose 11.8% from October, with 37.7% more orders. Sales per order fell 18.8%, from £539 to £437. A team planning fulfillment would underestimate the workload if it used sales growth alone. The [monthly data](/data/retail-monthly.json) counts each customer once per month.

![The UK accounted for £7.31 million, or 82% of eligible sales. The next largest markets were the Netherlands, Ireland, Germany and France.](/images/retail-market-opportunity.png)

## Recommendation

Use the spend list to examine margin and service risks. The frequency list contains more repeat buyers, but many may buy again without an offer.

For a retention pilot, agree on the minimum worthwhile gain with finance. Randomize eligible accounts within each spend band to outreach or a holdout. Compare contribution per assigned buyer after six months, including zero purchases, discounts and support costs. Expand only if the lower confidence bound on net contribution lift is positive and complaints stay below the agreed limit.

## Technical notes

![Of 541,909 invoice lines, 135,080 lacked customer IDs. After all filters, 397,884 lines remained for 4,338 customers.](/images/portfolio-retail-cleaning.svg)

I excluded cancellation invoices, nonpositive prices and quantities, and missing IDs. These flags overlap. I multiplied quantity by unit price on each remaining line. The result excludes returns and cannot measure net receipts or profit. I kept repeated lines because there is no reliable line identifier.

The [comparison data](/data/retail-account-comparison.json) contains only aggregates. The evaluation includes £5,060,623 of eligible later sales. The three rules use the same observation window and list size. The 5% and 20% alternatives test capacity sensitivity on the same period. Repeating this on another year would test stability.

The [full-period checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/docs/supporting-case-validation.md) verify the workbook hash and totals. Run [the time split](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) with `python scripts/recheck_sources.py retail`. Each top group rounds its size up to a whole customer.
