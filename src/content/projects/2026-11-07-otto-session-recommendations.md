---
title: "Which products belong in the next 20?"
date: 2026-11-07
capabilities:
  - data-science
  - data-engineering
domains:
  - product-growth
tags: ["Python","NumPy","Recommender evaluation"]
excerpt: "In a 216-million-event replay, showing items a shopper just viewed lifted weighted Recall@20 from 0.0057 to 0.4727—and exposed a hidden split between repeats and discovery."
problem: "Before investing in a complex recommendation model, should an e-commerce team recommend popular products or items the shopper just viewed? I tested both across clicks, carts, and orders."
result: "Adding recently viewed items lifted weighted Recall@20 from 0.0057 to 0.4727 over popularity alone. Orders drove 74% of that gain—while cart recall actually fell on longer shopping visits."
decision: "Use recent items as the baseline and measure repeat purchases separately from new-product discovery in a live controlled trial."
featured: false
published: true
kind: completed
codePath: tree/master/projects/growth-analytics/04-otto-session-recommendations
caseId: otto-session-recommendations
displayOrder: 6
evidenceManifest: /data/evidence/otto-session-recommendations.json
evidenceVisuals:
  - /images/otto-session-event-mix.png
  - /images/otto-baseline-recall.png
  - /images/otto-prefix-context-recall.png
header:
  teaser: /images/otto-baseline-recall.png
---

## Why every recommender starts with a strong baseline

Teams often rush straight to deep learning models for product recommendations. Without a simple, honest baseline first, it is impossible to know whether an expensive model actually understands shopper intent—or just rediscovers items the visitor already clicked.

Using the public **OTTO** e-commerce dataset (**12.9 million** shopping sessions and **216.7 million** events across four weeks in 2022), I asked two practical questions: how far does a simple "recently viewed plus popular" rule go, and does one blended headline score hide different shopper behaviors?

## How I evaluated future actions fairly

Shoppers interact in three distinct stages: **clicks** (`194.7M`), **add-to-carts** (`16.9M`), and **orders** (`5.1M`). Evaluating only clicks would ignore what actually drives revenue.

![Clicks dominate event volume at 194.7 million, compared with 16.9 million carts and 5.1 million orders—so a click-only score would ignore downstream buying.](/images/otto-session-event-mix.png)

To mimic real deployment without peeking at the future, I held out sessions from the final two days and truncated earlier sessions at the cutoff. After removing unknown items and visits with fewer than two events, **515,702 holdout sessions** remained. Each session was split into a visible beginning (**prefix**) and unseen future actions to predict using **Recall@20** (the share of future target items appearing anywhere in a 20-item list).

## Recent items crushed popularity—mostly on orders

I compared two zero-ML rules: the **20 most popular items** from training data versus up to **20 distinct items the shopper just viewed**, filling remaining slots with popular items.

| Action | Popularity | Recent + popular | Weight |
|---|---:|---:|---:|
| Next click | 0.0083 | 0.3180 | 10% |
| Cart | 0.0051 | 0.3080 | 30% |
| Order | 0.0055 | 0.5809 | 60% |

Overall weighted Recall@20 soared from **0.0057 to 0.4727**—an improvement of **0.4671**. Because orders carry a `60%` weight and reached `0.5809` recall (`56,830` of `97,828` pooled targets vs just `539` for popularity), **orders drove 74% of the total gain** (`+0.3452`).

![Adding recently viewed items lifted order recall from 0.0055 to 0.5809—capturing 56,830 of 97,828 future order targets versus 539 for popularity alone.](/images/otto-baseline-recall.png)

## One average score hid opposite trends by visit length

Splitting the holdout by how many events were visible before prediction exposed a classic blind spot behind the headline score. Overall weighted recall climbed from **0.416** on short visits (`1–3` events) to **0.499** on long visits (`9+` events).

Yet inside that climb, **orders and carts moved in opposite directions**:
- **Order recall rose** from **0.466 to 0.638**.
- **Cart recall fell** from **0.355 to 0.255**.

Longer browsing sessions likely reflect different shopping missions—such as comparing alternatives or exploring new options—rather than simply repeating what was already clicked.

![Overall weighted recall climbed from 0.416 on short visits to 0.499 on long visits, masking a reversal where order recall jumped (0.466 to 0.638) while cart recall dropped (0.355 to 0.255).](/images/otto-prefix-context-recall.png)

## What this means for product teams

A huge offline Recall@20 score from recent items does *not* prove recommendations create extra sales. Shoppers who already viewed a product often buy it anyway without a carousel. Treating a repeat-heavy rule as a discovery engine would misjudge whether a recommender helps visitors find *new* products they would otherwise miss.

## Recommendation

**Deploy the recent-item rule as your benchmark, and split offline and live evaluations into repeat versus discovery items.**

1. **Separate repeats from discovery.** Before funding a complex ranker, report Recall@20 separately for previously seen items ("recently viewed") and unseen catalog items ("discovery").
2. **Run a live randomized test.** Assign eligible visitors randomly to control or the recommendation module, logging impressions, slot positions, and stock availability.
3. **Judge by net business value.** Measure orders per visitor, contribution margin, and discovery of new items over a fixed window. Stop if the module merely shifts organic repeat orders into recommended clicks.

## Limitations and takeaway

Offline session logs have no persistent customer IDs, item descriptions, impressions, or revenue. They exclude cold-start products, and prefix-length groups are descriptive—they cannot prove that waiting for more clicks improves recommendations.

**Key takeaway.** A simple "recently viewed" baseline captured **58%** of future order targets across 515,702 visits, but hid falling cart recall on longer trips. Always beat this baseline—and separate repeats from discovery—before investing in heavy ML recommenders.

## Technical notes

**Split and scoring.** The [split and scoring script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/04-otto-session-recommendations/src/analyze.py) uses seed `42` and holds out the last two days of the 31 July–28 August 2022 UTC training release (`12,194,409` training sessions after dropping `189,024` short sessions). Click targets score the next click; cart and order denominators sum distinct future targets per session (capped at 20).

**Verification.** Weighted scores were recomputed from pooled hits and denominators in the [saved evaluation](/data/otto-session-recommendations-metrics.json). Source: [OTTO RecSys Dataset](https://github.com/otto-de/recsys-dataset#license) (CC BY 4.0).
