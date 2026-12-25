---
title: "Building a reliable event pipeline with dbt"
date: 2026-09-05
capabilities:
  - data-engineering
  - analytics-engineering
  - data-analytics
domains:
  - product-growth
tags: ["SQL","dbt","DuckDB","Python"]
excerpt: "Modeling 885,129 e-commerce events showed how funnel rules change conversion—and how a replay test caught a refresh bug that credited the wrong buyer."
problem: "Product teams disagree on conversion when event definitions and incremental refreshes drift. Which purchases belong in a funnel, and how do we ensure pipeline refreshes never credit the wrong customer?"
result: "Of 24,348 purchasing sessions, 20,699 followed an ordered view → cart → purchase path. A replay test caught a refresh bug that kept the purchase total right while attributing the sale to the wrong user."
decision: "Define ordered session funnels explicitly, pair session IDs with user IDs, and rebuild reporting tables when full snapshot files change."
featured: true
kind: flagship
codePath: tree/master/analytics
published: true
caseId: product-event-foundation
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

## Why "simple" conversion metrics quietly break

Every product team asks the same basic question: *"What share of visitors bought something?"* Yet two analysts querying the exact same event log can deliver different numbers—and even worse, an incremental pipeline refresh can pass a row-count check while secretly crediting revenue to the wrong shopper.

Using the public **REES46 electronics event log** (`885,129` events from 24 September 2020 to 28 February 2021), I built a clean **dbt + DuckDB** event pipeline to answer two questions: how much do funnel rules change reported conversion, and how do we prove data refreshes stay accurate when upstream snapshots revise history?

## Step order changes conversion far more than product matching

A shopper can generate multiple views, carts, and purchases in one visit—or jump straight to checkout from an email link. I compared three progressively stricter conversion rules across **490,633** identified user-sessions:

| Rule | Sessions | Share of identified sessions |
|---|---:|---:|
| Any purchase event | 24,348 | 4.96% |
| View → cart → purchase | 20,699 | 4.22% |
| All three on the same product | 20,658 | 4.21% |

Requiring an ordered `view → cart → purchase` journey removed **3,649 sessions** (`0.74 pp`). Requiring all three steps on the *exact same item* dropped only **41 more sessions**. Sequence matters far more than product-level matching here.

![Of 488,586 sessions with a recorded view, 41,232 added to cart—and 50.2% of those went on to complete a purchase in the same session.](/images/rees46-session-funnel.svg)

## Protect shopper identity and inspect session skew

Before aggregating, I audited event mix, missing keys, and session activity. Views make up **793,748** of the `885,129` events, compared with `54,035` carts and `37,346` purchases.

![Product views dominate the log at 793,748 events versus 54,035 carts and 37,346 purchases, meaning raw event totals overstate unique shoppers.](/images/rees46-event-mix.svg)

Two data-quality checks proved essential:
- **Shared session IDs:** `214` session IDs appeared across *multiple user IDs*. Pairing `(user_id, user_session)` gives **490,633** clean user-sessions instead of `490,398`, preventing one person's view from linking to another person's purchase.
- **Missing keys kept visible:** `165` events lacked a session ID. The quality mart preserves them for monitoring while the funnel excludes them.
- **Heavily skewed activity:** While the mean sits at **`1.80` events per session**, **71.33%** of user-sessions contain just **1 event** (`median = 1`, `P75 = 2`, `P90 = 3`, `P95 = 5`, `P99 = 11`, `max = 572`).

![The quality mart retains all 885,129 events—isolating 165 records missing a session ID so the conversion funnel excludes them cleanly.](/images/rees46-quality-checks.svg)

## How a "passing" total hid the wrong buyer

The most dangerous bug was silent. The upstream loader replaces the entire snapshot file on refresh, yet the original staging model appended only events at or after the latest timestamp. When I replayed a 6-row test fixture containing a **price correction**, a **deleted purchase**, and **two late events**, the old refresh kept the purchase *count* equal to `1`—passing a naive total check while showing the **wrong price and wrong buyer**:

| Second snapshot | Old refresh | Full rebuild |
|---|---:|---:|
| Event rows | 5 | 6 |
| Corrected price | 10 | 12 |
| Purchasing user ID | 100 | 101 |
| Sessions with a cart after a view | 1 | 2 |

Switching staging to a **full rebuild** fixed every mismatch and became an automated [replay test](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/check_event_replay.py). (The 6 rows are a targeted test fixture; the real dataset still yields `20,699` ordered sessions.)

## What this means for data teams

At 885k rows, a full DuckDB rebuild runs fast and eliminates silent drift from late events, deletions, or retroactive edits. Moving to incremental loads at larger scale only makes sense *after* the source guarantees a stable primary key and an explicit deletion feed. Meanwhile, reporting both the ordered funnel and the "any purchase" count side by side lets product teams diagnose missing tracking steps instead of hiding them.

## Recommendation

**Rebuild event tables on every replaced snapshot, verify buyer attribution alongside totals, and keep both funnel definitions visible.**

1. **Block release on identity bugs.** Reconcile purchase events to payment/order IDs for one full reporting week before launching a dashboard. Halt on mixed-user keys, unexplained order gaps, or impossible step counts.
2. **Monitor missing keys over time.** Track the share of events lacking a session ID against the historical `165 / 885,129` baseline and investigate sudden jumps before reading conversion shifts.
3. **Require change feeds before incrementalizing.** Stay on full rebuilds until upstream systems supply immutable keys and deletion tombstones.

## Limitations and takeaway

Clickstream purchase events alone cannot confirm settled payments or refunds. Ties sharing the exact same timestamp use source row order for reproducibility, which cannot guarantee true millisecond sequence.

**Key takeaway.** Reliable analytics starts beneath the dashboard: requiring ordered steps shifted conversion from `4.96%` to `4.22%`, `71%` of sessions stopped after one event, and a simple replay test caught a refresh bug that fooled row-count monitoring.

## Technical notes

![Python loads the raw export into DuckDB, where dbt separates typed events, ordered user-sessions, the daily funnel, and source-quality checks.](/images/rees46-model-grain.svg)

```sql
select sum(identified_sessions), sum(view_sessions),
       sum(cart_sessions), sum(purchase_sessions)
from fct_product_funnel
```

**Source and tests.** Data: [REES46 electronics export](https://data.rees46.com/datasets/electronics-events/electronics-events.csv.gz). The [dbt tests](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/analytics/tests) validate keys, dates, prices, and step order; the [sensitivity check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) recomputes each funnel rule directly from CSV.
