---
title: "Preventing triple-counted revenue"
date: 2026-09-05
categories: [analytics engineering]
tags: ["SQL","dbt","DuckDB","Python"]
excerpt: "Three filings repeated the same $245.122 billion revenue figure. Summing them would count one year three times."
problem: "How can a finance team chart annual performance when several filings report the same year? I built a model that keeps the reporting period and filing identity together."
result: "Three filings repeated the same $245.122 billion revenue figure. Summing them would count one year three times."
decision: "Pair income and revenue within one filing and review amendments before publishing."
featured: true
kind: flagship
artifactLabel: Data engineering
codePath: blob/master/analytics/models/marts/mart_financial_metrics.sql
published: true
caseId: financial-metrics
primaryTrack: analytics-engineering
secondaryTracks: [product-analytics]
displayOrder: 4
evidenceManifest: /data/evidence/financial-metrics.json
evidenceVisuals:
  - /images/sec-revenue-net-income.png
  - /images/sec-net-margin.png
  - /images/portfolio-sec-fact-grain.svg
header:
  teaser: /images/sec-revenue-net-income.png
---

## Three observations, one fiscal year

The [SEC Company Facts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) includes comparative figures from earlier years. I first tested whether repeated revenue represented revisions or unchanged copies. Summing all three observations for FY2024 would give **$735.366 billion**, triple the reported value.

| Filing date | FY2024 revenue | FY2024 net income |
|---|---:|---:|
| 30 Jul 2024 | $245.122B | $88.136B |
| 30 Jul 2025 | $245.122B | $88.136B |
| 29 Jul 2026 | $245.122B | $88.136B |

The values agree for 1 July 2023 through 30 June 2024. The model pairs USD revenue and net income within one accession and one annual period. It takes the most recent complete filing for that period. Staging preserves the other observations for review.

![Each fact keeps its reported concept, unit, period and filing accession. The fiscal year of the filing can differ from the year the fact describes.](/images/portfolio-sec-fact-grain.svg)

## Does the trend survive reconciliation?

![From FY2023 to FY2025, reported revenue rose from $211.9B to $281.7B. Net income rose from $72.4B to $101.8B.](/images/sec-revenue-net-income.png)

![Net margin rose from 34.1% to 36.1%. Most of the two-point increase occurred between FY2023 and FY2024.](/images/sec-net-margin.png)

I divided net income by revenue before rounding. The company totals cannot distinguish price, volume, mix or cost drivers. A product decision would need segment-level evidence.

## Recommendation

Use the reconciled view for a historical company dashboard. At each new filing, have finance compare the selected period, accession and amounts with the previous refresh. Hold publication if either measure is absent, the periods differ or a historical amount changes without review. Check all displayed years against the filing before approval.

## Technical notes

The [loader](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/load_sec_company_facts.py) retains 32,671 facts in this snapshot, including 1,173 form 8-K rows without a fiscal year. The annual model restricts forms to 10-K and 10-K/A, periods to FY, durations to 300–380 days and units to USD. It labels the year by period end for this issuer.

The revenue tags are `Revenues` and `RevenueFromContractWithCustomerExcludingAssessedTax`, in that order of preference. The second supplied FY2024 revenue. Net income uses `NetIncomeLoss`.

```sql
select fiscal_year, period_end, accession, revenue,
       net_income, round(100 * net_margin, 2) as margin_pct
from mart_financial_metrics
where fiscal_year between 2023 and 2025
order by fiscal_year
```

The [regression test](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/tests/assert_financial_metrics_are_reconciled.sql) uses a deliberately mismatched filing fixture. The [independent source check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) verifies the three filings and chart figures.
