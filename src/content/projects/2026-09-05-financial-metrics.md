---
title: "Preventing triple-counted revenue"
date: 2026-09-05
capabilities:
  - analytics-engineering
  - data-engineering
  - business-intelligence
domains:
  - finance-commercial
tags: ["SQL","dbt","DuckDB","Python"]
excerpt: "In SEC filing feeds, three separate 10-Ks repeated the exact same $245.122B revenue figure. A naive sum would count Microsoft's FY2024 three times."
problem: "Public financial APIs repeat historical years inside newer filings. How should an analytics team model annual revenue and profit without double-counting—or mixing mismatched filings?"
result: "Three consecutive 10-K filings repeated the identical $245.122B FY2024 revenue figure. Pairing revenue and net income inside one filing accession eliminates triple-counting ($735.366B error)."
decision: "Pair income and revenue strictly within one filing and period, and review amended or restated values before publishing dashboards."
featured: false
kind: completed
codePath: blob/master/analytics/models/marts/mart_financial_metrics.sql
published: true
caseId: financial-metrics
displayOrder: 5
evidenceManifest: /data/evidence/financial-metrics.json
evidenceVisuals:
  - /images/sec-revenue-net-income.png
  - /images/sec-net-margin.png
  - /images/portfolio-sec-fact-grain.svg
header:
  teaser: /images/sec-revenue-net-income.png
---

## Why public financial APIs quietly triple-count revenue

Public companies include two or three prior years of comparative numbers inside every annual `10-K` filing. When an API flattens all those filings into one table, a single fiscal year appears multiple times. Summing or joining casually can silently multiply revenue—or pair last year's revenue with a restated net income from a different filing.

Using Microsoft's **SEC Company Facts API** snapshot (`32,671` raw facts), I built a reconciled **dbt + DuckDB** financial mart to answer two questions: were repeated FY2024 rows accounting revisions or exact copies, and how do we guarantee every reported margin pairs facts from the exact same filing and period?

## Three filings reported the exact same fiscal year

Inspecting Microsoft's FY2024 (`1 July 2023–30 June 2024`) revealed three identical entries across three annual filings. Summing them naively would report **$735.366 billion**—triple Microsoft's true annual revenue:

| Filing date | FY2024 revenue | FY2024 net income |
|---|---:|---:|
| 30 Jul 2024 | $245.122B | $88.136B |
| 30 Jul 2025 | $245.122B | $88.136B |
| 29 Jul 2026 | $245.122B | $88.136B |

To prevent both duplicate summing and cross-filing mismatches, the model pairs USD revenue and net income strictly inside the **same filing accession** and **same fiscal period**, selecting the most recent *complete* filing while keeping earlier copies in staging for auditability.

![Keeping each fact's concept, unit, period, and filing accession explicit prevents mixing FY2024 revenue from one filing with restated income from another.](/images/portfolio-sec-fact-grain.svg)

## Reconciled growth—and what company totals still hide

Once reconciled cleanly, Microsoft's three-year headline trajectory is unambiguous: reported **revenue climbed from $211.9B in FY2023 to $281.7B in FY2025**, while **net income grew from $72.4B to $101.8B**.

![Reconciled annual totals rose steadily across all three fiscal years: revenue reached $281.7B and net income reached $101.8B in FY2025.](/images/sec-revenue-net-income.png)

Net margin expanded by **2.0 percentage points** (**34.1% → 36.1%**), with most of that gain occurring between FY2023 and FY2024.

![Net margin climbed from 34.1% to 36.1% over FY2023–FY2025, front-loaded between FY2023 and FY2024.](/images/sec-net-margin.png)

Notice, however, what a single company-wide ratio *cannot* show. These totals average across cloud, productivity software, and hardware without exposing segment-level dispersion. You cannot tell whether margin expansion came from pricing power, cloud mix, or lower costs—segment and product margin distributions are required before reallocating capital.

## Recommendation

**Use the filing-paired mart for company-level reporting and gate every new filing refresh behind a reconciliation check.**

1. **Audit every refresh.** Whenever a new `10-K` or `10-K/A` arrives, have finance compare the selected period, filing accession, revenue, and net income against the previous snapshot.
2. **Hold publication on anomalies.** Block dashboard updates automatically if either metric is missing, periods disagree, or a prior-year amount shifts without sign-off.
3. **Add segment detail for operating decisions.** Keep these reconciled totals strictly for historical executive summaries; pull segment-level filings before evaluating product-line investment.

## Limitations and takeaway

Company-wide annual filings cover only three fiscal years and hide intra-year seasonality, currency impacts, and business-unit margin spread.

**Key takeaway.** In regulatory data feeds, keeping filing identity and fiscal period locked together stops a `$735B` triple-count error and protects automated margin calculations from silent restatement mismatches.

## Technical notes

**Model filters and tag rules.** The [loader](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/load_sec_company_facts.py) retains `32,671` facts (including `1,173` Form `8-K` rows without a fiscal year). The annual mart filters to `10-K` and `10-K/A`, `FY` periods, `300–380`-day durations, and `USD`, preferring `Revenues` then `RevenueFromContractWithCustomerExcludingAssessedTax` (which supplied FY2024), paired with `NetIncomeLoss`.

```sql
select fiscal_year, period_end, accession, revenue,
       net_income, round(100 * net_margin, 2) as margin_pct
from mart_financial_metrics
where fiscal_year between 2023 and 2025
order by fiscal_year
```

**Verification.** The [regression test](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/analytics/tests/assert_financial_metrics_are_reconciled.sql) injects a deliberately mismatched filing fixture. The [source check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) independently confirms all three filings and chart totals. Source: [SEC Company Facts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).
