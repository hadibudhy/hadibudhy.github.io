---
title: "Building a reliable product funnel"
date: 2026-09-05
categories: [analytics engineering]
tags: ["SQL","dbt","DuckDB","Python"]
excerpt: "Of 490,633 sessions, 24,348 contained a purchase event. Requiring a view and a cart first reduced that count to 20,699."
problem: "Which purchase events belong in a conversion funnel? I built two dbt marts to distinguish a customer journey from a collection of event counts."
result: "Of 490,633 sessions, 24,348 contained a purchase event. Requiring a view and a cart first reduced that count to 20,699."
featured: true
kind: flagship
artifactLabel: Data engineering
codePath: tree/master/analytics
published: true
caseId: product-event-foundation
primaryTrack: analytics-engineering
secondaryTracks: [product-analytics]
displayOrder: 1
evidenceManifest: /data/evidence/product-event-foundation.json
evidenceVisuals:
  - /images/rees46-event-mix.svg
  - /images/rees46-quality-checks.svg
  - /images/rees46-session-funnel.svg
  - /images/rees46-model-grain.svg
header:
  teaser: /images/rees46-event-mix.svg
---

## Which definition changes the answer?

The [REES46 electronics export](https://data.rees46.com/datasets/electronics-events/electronics-events.csv.gz) contains **885,129 events** from 24 September 2020 through 28 February 2021. A product team could count purchases, purchasing sessions or completed journeys. Each answers a different question.

I tested the sequence requirement first. Counting any purchase includes 3,649 sessions without a recorded view followed by a cart before purchase. Returning customers, missing events and journeys that cross session boundaries could all explain the gap.

| Rule | Sessions | Share of identified sessions |
|---|---:|---:|
| Any purchase event | 24,348 | 4.96% |
| View → cart → purchase | 20,699 | 4.22% |
| All three on the same product | 20,658 | 4.21% |

Requiring the same item removed only **41 more sessions**. Sequence matters much more than product matching in this export. For product-level reporting I would still require a common product ID.

![Of 488,586 sessions with a view, 41,232 reached a later cart. Of those sessions, 50.2% included a later purchase.](/images/rees46-session-funnel.svg)

## Counting without merging shoppers

![The source records 793,748 views, 54,035 carts and 37,346 purchases. A session can contain several of each.](/images/rees46-event-mix.svg)

I found 214 session IDs shared by multiple users. Grouping by ID alone gives 490,398 sessions. Pairing it with the user ID gives 490,633. The difference is small in aggregate, but a shared key can join one person’s view to another person’s purchase.

![The quality mart retains all events, including 165 without a session ID. The funnel excludes those 165.](/images/rees46-quality-checks.svg)

## Recommendation

Use the ordered session measure to diagnose navigation. Keep the any-purchase count alongside it so the product team can investigate missing steps. A purchase event alone cannot confirm payment.

Before a dashboard launch, have engineering reconcile purchase events to order IDs for a complete reporting week. Block release on mixed-user keys, unexplained order mismatches or impossible step counts. Monitor the missing-session share against the historical 165 of 885,129 and investigate changes before interpreting conversion.

## Technical notes

![Python loads raw events into DuckDB. dbt separates typed events, ordered sessions, the daily funnel and source quality.](/images/rees46-model-grain.svg)

The order is event time, source row, then event ID. Source order breaks ties reproducibly but cannot establish the true sequence of simultaneous actions. Sessions use their first view date, or their first event date if no view exists.

```sql
select sum(identified_sessions), sum(view_sessions),
       sum(cart_sessions), sum(purchase_sessions)
from fct_product_funnel
```

The [loader and full build](https://github.com/hadibudhy/hadibudhy.github.io#reproduce-the-product-event-model) use the source snapshot. The [SQL tests](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/analytics/tests) check keys, dates, prices and step order. The [sensitivity check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) recalculates each rule from the CSV.
