---
title: "Do brand and color improve search?"
date: 2026-11-07
categories: [product analytics, search relevance]
tags: ["Python","Polars","Ranking","Bootstrap"]
excerpt: "Across 8,956 queries, the top ten gained 264 exact matches but also 14 irrelevant results. The ranking score improved only slightly."
problem: "A search team can add catalog fields to its ranking score, but each field adds processing and maintenance. I tested whether metadata helps beyond title matching."
result: "Across 8,956 queries, the top ten gained 264 exact matches but also 14 irrelevant results. The ranking score improved only slightly."
decision: "Review failed searches before testing the ranking change with shoppers."
featured: false
published: true
kind: completed
artifactLabel: Product analytics
codePath: tree/master/projects/growth-analytics/05-amazon-search-relevance
caseId: amazon-search-relevance
primaryTrack: product-analytics
secondaryTracks: []
displayOrder: 6
evidenceManifest: /data/evidence/amazon-search-ranking.json
evidenceVisuals:
  - /images/amazon-esci-label-distribution.png
  - /images/amazon-search-ranking-ndcg.png
  - /images/amazon-search-top10-labels.png
header:
  teaser: /images/amazon-search-ranking-ndcg.png
---

## Test the simplest ranker first

The [Amazon Shopping Queries benchmark](https://github.com/amazon-science/esci-data) supplies preselected products for each query. I compared title matching with a weighted combination of title, brand, color, bullets and description. The first question was whether a shopper would see better items near the top.

I joined 601,354 US judgments to product metadata using locale and product ID. All 482,105 candidate products matched. Descriptions were blank for 47.8%, color for 32.2%, bullets for 13.2% and brand for 5.6%. Missing fields contribute no matching terms.

![The US slice contains 20,888 training queries and 8,956 test queries. Both include exact matches, substitutes, complements and irrelevant items.](/images/amazon-esci-label-distribution.png)

## The ranking score improved slightly

Normalized discounted cumulative gain (nDCG) gives more credit to relevant items near the top. I averaged the score across queries, then resampled the same queries for both methods to estimate the uncertainty in their difference.

| Measure | Title | Added fields | Gain and 95% interval |
|---|---:|---:|---:|
| Full list | 0.7965 | 0.7982 | +0.0017 [0.0006, 0.0030] |
| Top ten | 0.6670 | 0.6709 | +0.0038 [0.0024, 0.0055] |

![Brand and color improved both scores on the held-out split. Differences use unrounded scores.](/images/amazon-search-ranking-ndcg.png)

### Did irrelevant items disappear?

Across 89,468 top-ten positions, exact matches rose from 43,604 to 43,868. Irrelevant items also rose, from 12,292 to 12,306. The aggregate improvement can come from better ordering even if the list still contains irrelevant items.

![Exact matches moved from 48.7% to 49.0% of positions. Irrelevant results moved from 13.7% to 13.8%.](/images/amazon-search-top10-labels.png)

## Recommendation

Keep title matching as the baseline. First inspect queries with missing attributes and queries where irrelevant items moved up. If the errors are acceptable, randomize a small share of search users to the new score. At a preplanned sample size, compare purchases per search user, reformulation and latency. Retain the baseline unless the gain justifies the added cost.

The benchmark measures reranking within fixed lists. It cannot test catalog retrieval, click behavior or revenue.

## Technical notes

I estimated inverse document frequency on 16,710 calibration queries and selected field weights on 4,178 tuning queries. The winning weights were 1 for title, 0.5 each for brand and color, and zero for bullets and descriptions. Product ID breaks ties. The test split stayed separate.

The [scoring code](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/05-amazon-search-relevance/src/analyze.py) uses gains of 1 for Exact, 0.1 for Complement, 0.01 for Substitute and 0 for Irrelevant. The top-ten measure is a local diagnostic. The [saved metrics](/data/amazon-search-ranking-metrics.json) include the weight grid and intervals from 2,000 paired bootstrap resamples with seed 42.
