---
title: "Which products belong in the next 20?"
date: 2026-11-07
categories: [product analytics, recommenders]
tags: ["Python","NumPy","Recommender evaluation"]
excerpt: "Recent items improved weighted Recall@20 from 0.0057 to 0.4727 over popularity alone. Orders accounted for 74% of the gain."
problem: "Should a recommender start with popular products or items the shopper just viewed? I tested candidate retrieval separately for future clicks, carts and orders."
result: "Recent items improved weighted Recall@20 from 0.0057 to 0.4727 over popularity alone. Orders accounted for 74% of the gain."
decision: "Measure repeat purchases and discovery separately in a controlled trial."
featured: false
published: true
kind: completed
artifactLabel: Product analytics
codePath: tree/master/projects/growth-analytics/04-otto-session-recommendations
caseId: otto-session-recommendations
primaryTrack: product-analytics
secondaryTracks: []
displayOrder: 7
evidenceManifest: /data/evidence/otto-session-recommendations.json
evidenceVisuals:
  - /images/otto-session-event-mix.png
  - /images/otto-baseline-recall.png
  - /images/otto-prefix-context-recall.png
header:
  teaser: /images/otto-baseline-recall.png
---

## Keep later actions out of the inputs

The [OTTO training file](https://github.com/otto-de/recsys-dataset) spans 31 July to 28 August 2022 UTC. It contains 12,899,779 sessions and 216,716,096 events. A session represents a visit, with no persistent customer identity or item descriptions.

![Clicks account for 194.7 million events, compared with 16.9 million carts and 5.1 million orders. A click-only evaluation would miss downstream actions.](/images/otto-session-event-mix.png)

I held out sessions starting in the final two days and truncated earlier sessions at the cutoff. After removing unknown items and sessions with fewer than two remaining events, 515,702 of 516,346 holdout sessions remained. I split each into a visible prefix and later targets.

## Test retrieval before adding a model

I compared the 20 most popular training items for each action with up to 20 distinct recent items from the prefix, filling empty positions with popularity. Recall measures how many later targets the list contains. It gives no credit for showing one hit earlier than another.

| Action | Popularity | Recent + popular | Weight |
|---|---:|---:|---:|
| Next click | 0.0083 | 0.3180 | 10% |
| Cart | 0.0051 | 0.3080 | 30% |
| Order | 0.0055 | 0.5809 | 60% |

![Recent items plus popularity retrieved 56,830 of 97,828 pooled order targets, compared with 539 for popularity.](/images/otto-baseline-recall.png)

The order component adds **0.3452** to a total score gain of **0.4671**. The weights explain part of its importance. A shopper who already selected an item may naturally return to it, even if a recommendation never appears.

### More context helps some actions more than others

![Weighted recall rose from 0.416 for one to three visible events to 0.499 for nine or more.](/images/otto-prefix-context-recall.png)

Order recall rose from 0.466 to 0.638 across these groups, but cart recall fell from 0.355 to 0.255. Longer sessions can reflect different shopping goals. The aggregate score hides that reversal.

## Recommendation

Use the recent-item rule as a baseline. Before testing a complex ranker, split future targets into previously seen and new items. A repeat-heavy result may support a “recently viewed” module while saying little about discovery.

For a product test, randomize eligible visitors and record impressions, positions and availability. Judge the result after a fixed window on orders per visitor, contribution and discovery of new items. Stop if the module merely displaces organic orders. The offline data has no exposure or revenue measures.

## Technical notes

The [split and scoring script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/04-otto-session-recommendations/src/analyze.py) uses seed 42. Removing 189,024 short training sessions leaves 12,194,409. Click targets use the next click. Cart and order denominators sum the distinct future targets per session, capped at 20 for each action.

I recomputed the weighted score from pooled hits and denominators in the [saved evaluation](/data/otto-session-recommendations-metrics.json). The holdout excludes cold-start items. Prefix groups are descriptive, so they cannot tell us whether waiting for more events would improve the experience. The [OTTO data](https://github.com/otto-de/recsys-dataset#license) is licensed under CC BY 4.0.
