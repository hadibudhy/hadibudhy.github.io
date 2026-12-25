---
title: "Do brand and color improve search?"
date: 2026-11-07
capabilities:
  - data-science
  - data-analytics
domains:
  - product-growth
tags: ["Python","Polars","Ranking","Bootstrap"]
excerpt: "Across 8,956 shopping queries, adding brand and color lifted exact top-10 matches by 264—but also let 14 more irrelevant items sneak into the top ten."
problem: "Adding extra product attributes to search ranking increases indexing and maintenance costs. Does matching brand, color, bullets, and descriptions beat simple title matching?"
result: "Across 8,956 test queries, adding brand and color raised full-list nDCG by just +0.0017 (0.7965 to 0.7982). The top ten gained 264 exact matches alongside 14 extra irrelevant results."
decision: "Keep title matching as the default baseline. Inspect queries with missing attributes and irrelevant regressions before running a live shopper test."
featured: false
published: true
kind: completed
codePath: tree/master/projects/growth-analytics/05-amazon-search-relevance
caseId: amazon-search-relevance
displayOrder: 7
evidenceManifest: /data/evidence/amazon-search-ranking.json
evidenceVisuals:
  - /images/amazon-esci-label-distribution.png
  - /images/amazon-search-ranking-ndcg.png
  - /images/amazon-search-top10-labels.png
header:
  teaser: /images/amazon-search-ranking-ndcg.png
---

## Why extra search fields must earn their cost

Search teams often assume more product text automatically means better results. Yet every additional field—brand, color, bullet points, long descriptions—adds indexing overhead, storage cost, and new ways for noisy text to drown out the actual product name.

Using the US slice of **Amazon's Shopping Queries (ESCI) benchmark**, I tested a simple question: compared to matching the product **title** alone, do extra catalog fields genuinely put better products in the top ten?

## Check catalog completeness before tuning weights

I joined **601,354** US query–product judgments to **482,105** candidate products (100% match rate). Before scoring, I checked how often fields were actually populated. **Descriptions were blank for 47.8%** of products, **color for 32.2%**, **bullets for 13.2%**, and **brand for 5.6%**. Empty fields contribute zero matching terms—quietly handicapping products with thin catalog data.

![The US slice splits cleanly by query ID into 20,888 training queries and 8,956 test queries spanning exact matches, substitutes, complements, and irrelevant items.](/images/amazon-esci-label-distribution.png)

## Brand and color helped slightly; bullets and descriptions hurt

I evaluated rankings with **nDCG** (a ranking score from `0` to `1` that rewards putting the most relevant items highest). Field weights were tuned strictly on training queries: **title (`1.0`), brand (`0.5`), and color (`0.5`)** won, while **bullets (`0.0`) and descriptions (`0.0`)** actually lowered tuning accuracy on every single configuration tested. On the 24-point tuning grid, nDCG ranged from **0.7812 to 0.7937**.

On the held-out **8,956 test queries**, adding brand and color delivered a small but statistically positive gain (95% paired bootstrap intervals exclude zero):

| Measure | Title | Added fields | Gain and 95% interval |
|---|---:|---:|---:|
| Full list | 0.7965 | 0.7982 | +0.0017 [0.0006, 0.0030] |
| Top ten | 0.6670 | 0.6709 | +0.0038 [0.0024, 0.0055] |

![Adding brand and color edged both full-list nDCG (+0.0017) and top-10 nDCG (+0.0038) ahead of title-only matching on held-out queries.](/images/amazon-search-ranking-ndcg.png)

## A small average gain can still hide regressions

To translate nDCG into what shoppers actually see, I counted exact labels across all **89,468 top-ten positions**. **Exact matches rose from 43,604 to 43,868 (+264)**—yet **irrelevant results also crept up, from 12,292 to 12,306 (+14)**.

Furthermore, a tiny average gain (`+0.0017`) hides the per-query win, tie, and loss distribution—some searches improve while others slip, especially when color (`32.2%`) or brand (`5.6%`) is blank.

![Top-ten exact matches edged up from 48.7% to 49.0% of slots, while irrelevant items also rose slightly from 13.7% to 13.8%.](/images/amazon-search-top10-labels.png)

## What this means for search teams

Throwing long marketing copy (bullets and descriptions) into lexical search made rankings *worse*, not better. Adding clean structured fields (brand and color) delivered a real but modest bump—likely worth testing only if missing attributes are audited and maintenance costs stay low.

## Recommendation

**Keep title matching as the default baseline until you audit failure cases and verify shopper impact live.**

1. **Inspect regressions first.** Review queries where irrelevant items moved into the top ten and check how blank brand/color fields affect ranking fairness.
2. **Run a small live search test.** Randomize a limited share of search users to the title + brand + color score at a pre-planned sample size.
3. **Gate on shopper outcomes and cost.** Compare purchases per search user, query reformulations, and latency. Keep the simpler title baseline unless real gains justify engineering overhead.

## Limitations and takeaway

This benchmark measures reranking within *preselected* candidate lists, not catalog-wide retrieval, click behavior, or revenue. Because the raw ESCI parquet files are not stored locally in this workspace, per-query win/tie/loss counts remain an open follow-up rather than an estimated figure.

**Key takeaway.** More text does not equal better search: bullets and descriptions hurt tuning scores, while brand and color added just `+0.0017` nDCG alongside `14` extra irrelevant top-ten results.

## Technical notes

**Tuning and uncertainty.** Inverse document frequency used `16,710` calibration queries; weights used `4,178` tuning queries; the `8,956`-query test split stayed untouched. Ties break by product ID. Gains use Amazon's TREC mapping (`E = 1.0`, `C = 0.1`, `S = 0.01`, `I = 0.0`). Intervals come from `2,000` paired query bootstrap resamples (seed `42`).

**Code and data.** See the [scoring code](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/05-amazon-search-relevance/src/analyze.py) and [saved metrics](/data/amazon-search-ranking-metrics.json). Source: [Amazon Science ESCI Dataset](https://github.com/amazon-science/esci-data) (Apache-2.0).
