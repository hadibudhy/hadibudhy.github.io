# Olist | Sales and revenue operations

**Decision.** Verify order coverage and run a seller onboarding pilot across both search channels before reallocating acquisition spend. The linked 30-day activation rates are close. Paid search leads on recorded merchandise value, but the uncertainty interval admits a reversal.

[Portfolio study](../../src/content/projects/2026-12-21-olist-revops.md) · [Decision protocol](PLAN.md) · [Aggregate results](../../public/data/olist-revops-metrics.json) · [Evidence manifest](../../public/data/evidence/olist-revops.json)

## Reproduce from source

Use the two anonymized datasets from Olist. The analysis used version 2 of each distribution. Save the original ZIP archives without extracting or repacking them.

| Olist release | Local file under `analysis_data/portfolio-sources/` |
|---|---|
| [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) | `olist-funnel.zip` |
| [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | `olist-commerce.zip` |

Run these commands from the repository root with Python 3.11. The first command writes the aggregate JSON, the second independently reconstructs the comparison from the source and the third produces graphics and the evidence manifest.

```bash
python -m pip install numpy==2.4.6 pandas==3.0.5 duckdb==1.5.4 matplotlib==3.11.0 pytest
python projects/olist-revops/analyze.py
python projects/olist-revops/check.py
python projects/olist-revops/publish.py
python -m pytest analytics/tests/test_olist_revops.py -q
python scripts/verify_published_evidence.py
```

Keep the raw files outside Git. A source checksum mismatch stops the analysis. The graphics use the repository's shared theme and Arial. Fonts may affect rendered hashes.

## Measurement contract

- **Qualification.** One sampled `mql_id` is one lead. There are 8,000 distinct IDs. One business may submit more than one lead. Keep missing origins in the overall count. Rank channels by full-file lead volume before looking at outcomes. Exclude unknown or blank categories from named channels.
- **Win.** Link the 842 wins one-to-one to leads by `mql_id`. Each winning seller ID appears once. Restrict contacts to January–May 2018. Remove one negative lag. A timely win occurs on contact day 0 through 29 inclusive, using dates because the contact time is unavailable.
- **Order.** Match `order_id` from lines to a single order, then join the line's `seller_id` to its win. Include purchase timestamps from the win up to, but excluding, day 14, 30 or 60. Assume compatible local timestamps. Use status delivered at the final snapshot. An order can count for multiple sellers. Each seller receives only its own lines.
- **Value.** Sum item price in integer centavos. Divide by 100 and the eligible lead count. The dataset does not identify take rate, true seller payouts, marketing costs or margins. The headline monetary comparison is measured in Brazilian reais per lead. Do not use self-reported monthly revenue as a proxy for actual sales.
- **Cutoff.** All timely wins in the cohort can fit the 60-day purchase window before 29 August 2018. This creates nominally comparable follow-up. The final weeks may still undercount delivered purchases because fulfillment and extract coverage vary. The all-status check measures this sensitivity only partially.

## Analytical checks

| Check | Result | Interpretation |
|---|---|---|
| Equal follow-up in raw join | Rejected | 17 wins occur after the last purchase. Only 380 of 842 sellers link to items. |
| Stable activation leader | Inconclusive | Organic leads at 14 days. Paid leads at 30 and 60 days before adjustment. At 30 days the month adjustment reverses the order. |
| Paid search item value | Descriptively higher, budget case inconclusive | The lead survives removing the largest seller's value and splitting the calendar, but its monthly adjusted interval contains zero. |

The five month weights are the shares of 3,968 eligible leads in the three named sources. Within each source, multiply its monthly win rates, linked activation rates and merchandise values per lead by these common weights. For uncertainty, resample each month and source at its observed size with replacement using multinomial counts, seed 42 and 5,000 repetitions. Use the 2.5th and 97.5th percentiles of paired contrasts across draws. The public JSON stores organic minus paid. To present paid minus organic, negate and reverse both endpoints.

**Robustness.** The reported value advantage remains when all order statuses are included (R$9.99 vs R$4.20). Excluding the single largest linked seller's value per channel keeps the original lead denominator. In January–March, paid led on observed activation, 2.17% vs 1.44%. In April–May, organic led, 2.60% vs 1.67%. That instability limits conclusions about present performance. The bootstrap is conditional on observed samples, treats lead IDs as independent and does not address missing links or causal selection.

## Operational handoff

Before testing, confirm lead identity, activation timestamps and current channel costs in internal systems. Randomize at seller level within source and week. Select the sample size from a break-even contribution rule before assigning sellers. Track the proportion with a purchase within 30 days that matures to delivered, and net contribution at 60 days including support cost and refunds. Freeze follow-up before comparing arms. Test marketing spend separately. No observed intervention, savings or revenue uplift is claimed.

## Attribution

Olist provided the two source releases linked above. They are licensed under [Creative Commons Attribution–NonCommercial–ShareAlike 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Derived data, tables and charts in this study retain those terms. Changes include joining, filtering, aggregation, month adjustment, resampling and visualization. No affiliation or endorsement is implied.
