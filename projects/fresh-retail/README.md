# FreshRetailNet-50K | A weekly review list for fresh grocery buyers

**Recommendation.** Start a controlled test of local quotas, ranking products within each store by their prior 28 days of partial-day flags. Keep a model running in parallel. At 5,000 reviews the local rule included 896 stores, 41 more than a single central ranking. It covered 625 fewer flags, a cost of 0.077 percentage points. No operational change was made.

[Read the study](../../src/content/projects/2026-12-19-fresh-retail-stockouts.md) · [Decision protocol](PLAN.md) · [Executed review notebook](review.ipynb) · [Results](../../public/data/fresh-retail-metrics.json) · [Evidence](../../public/data/evidence/fresh-retail.json)

## Source and scope

Dingdong-Inc released [FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Wang et al. (2025), [FreshRetailNet-50K, revised paper](https://arxiv.org/abs/2505.16319), describe the combination of online orders, warehouse observations, calendars and weather from 18 Chinese cities. I used the [publisher’s dictionary](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/blob/main/README.md) and inspected the [reference implementation](https://github.com/Dingdong-Inc/frn-50k-baseline).

The authors investigate censored demand recovery. This study evaluates a different decision with an observable outcome. It measures coverage of future availability flags and forecast error on recorded sales. Do not compare these scores with the paper's demand-recovery leaderboard. The weekly lists, forecasts, checks and figures are original transformations of the two published files.

## Reproduction

Run from the root of this repository using Python 3.11 in a dedicated analysis environment. The existing CI environment checks committed aggregates without installing the project’s modeling stack. The model run used Python 3.11.9 and the versions recorded in [requirements.txt](requirements.txt). Matplotlib uses the repository’s shared theme and Arial. Different font installations can change PNG hashes.

```bash
python -m pip install -r projects/fresh-retail/requirements.txt
```

The two files belong in the Git-ignored `analysis_data/portfolio-sources` directory. The following Python snippet uses exclusive creation to protect existing inputs. If a download fails, check the incomplete file against the expected hash before retrying.

```python
from pathlib import Path
from urllib.request import urlopen
from shutil import copyfileobj

directory = Path("analysis_data/portfolio-sources")
directory.mkdir(parents=True, exist_ok=True)
revision = "c374e85975c82816c495acfa904cc55ab14a47d3"
base = "https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/resolve"
for split in ("train", "eval"):
    target = directory / f"fresh-{split}.parquet"
    if not target.exists():
        with urlopen(f"{base}/{revision}/data/{split}.parquet", timeout=120) as src, target.open("xb") as dst:
            copyfileobj(src, dst)
```

```bash
python projects/fresh-retail/prepare.py
python projects/fresh-retail/analyze.py
python projects/fresh-retail/check.py
python -m pytest projects/fresh-retail/test_methods.py -q
```

1. **Prepare.** [prepare.py](prepare.py) validates both SHA-256 digests before reading each file. It scans hourly arrays in batches and writes a compact daily panel and audit under `tmp/frn`.
2. **Backtest.** [analyze.py](analyze.py) checks the intermediate digest, computes all scores and writes `results.json` and local final-week scores. Compare this result with the committed aggregates before refreshing any publication files.
3. **Cross-check.** [check.py](check.py) runs [check.sql](check.sql) using raw Parquet with DuckDB. It reconstructs final outcomes, six central rankings at three capacities, the local rule, sales-group deltas and 12 sales comparisons. It imports only the model predictions and seeded tie ordering from the Python score file. It does not independently train the model.
4. **Inspect.** Run [review.ipynb](review.ipynb) to reconstruct the main arithmetic from the published aggregates without the raw data. The notebook checks the metrics digest and exposes the denominators behind each conclusion.

After reviewing differences, the following commands regenerate the three figures, aggregate file and evidence manifest, then test them. Publication requires the checked results digest. Text hashes normalize CRLF to LF.

```bash
python projects/fresh-retail/publish.py
python scripts/verify_published_evidence.py
python -m pytest analytics/tests/test_fresh_retail.py -q
npm run build
python scripts/test_export.py
```

## Data contract and decisions

| Fields | Meaning and handling |
|---|---|
| `city_id`, `store_id` | Encoded locations. Every store maps to one city. The panel contains 898 stores. |
| `management_group_id`, `first_category_id`, `second_category_id`, `third_category_id`, `product_id` | The respective counts are 7, 32, 84, 233 and 865. Each product has one observed category path. The files and card agree on 865 IDs. The paper's abstract says 863. No product names are inferred. |
| `dt` | Calendar date. A pair is a store and a product. Exactly 50,000 pairs have all 97 dates. The source contains a selected assortment, with no cold-start examples in the final week. |
| `sale_amount`, `hours_sale` | Globally normalized quantities. The 24 hourly values reconcile to the daily total within 0.000001. Use 24 hours only for the daily zero-sales diagnostic. Sales forecasting and ranking features use the 16-hour window. |
| `hours_stock_status`, `stock_hour6_22_cnt` | Binary hourly observations and the publisher's derived count. Python positions 6 through 21 exactly reproduce every daily count. A 1 marks a stockout signal. It does not imply 60 minutes of zero availability. |
| `discount` | A ratio of 1 means no discount. In training, 16,039 observations were zero and 34 exceeded one. Another 1,300 zeros appeared in evaluation. Preserve those values as a separate historical count. Do not infer free goods, price increases or causal promotion effects. |
| `holiday_flag`, `activity_flag` | Binary calendar and activity indicators. Excluded to avoid assumptions about which future activity plans were known. |
| `precpt`, `avg_temperature`, `avg_humidity`, `avg_wind_level` | Weather observations. Actual future weather is unavailable when placing a weekly forecast. Excluded throughout. |

There were no missing fields, negative sales, nonfinite numeric values, malformed arrays or duplicate pair-days. A key check alone cannot establish commercial accuracy. Selection into a complete panel, feed timing, delisting, substitution and replenishment policy may affect measured persistence.

## Forecast design

The pipeline uses 28 trailing days to score a Wednesday–Tuesday week. Training starts with the 1 May 2024 forecast origin. At the first scored origin, 29 May, four labels per pair have matured. At the final origin, 26 June, eight labels per pair have matured. No target overlaps its own feature window. Earlier evaluation periods become history only after they finish.

A lightweight LightGBM regression predicts a weekly count bounded to 0–105. Each of four past weeks contributes partial hours, affected days, full-day outages and sales. The model also sees the partial-hour mean, the last two days of sales and partial flags, zero-sales days in the past week and two historical discount counts. It uses 55 rounds, 15 leaves, minimum 200 rows per leaf, learning rate 0.08 and seed 402. I chose a small fixed model for a nonlinear comparison without searching the final week. No IDs enter the estimator.

The four transparent rankings use seven days of partial hours, 28 days of partial hours divided by four, seven days of total flags and seven days of zero window sales. A seeded permutation breaks equal scores. Local allocation assigns the floor of each store’s proportional share, then distributes leftovers in descending remainder order with store ID breaking ties. The sample’s product count is a proxy for workload. No payroll data verifies proportional staffing.

Coverage equals selected target hours divided by all target hours. A target hour is a flagged slot on a day with 1–15 flags. Each review is one pair, even with repeated interruptions. Random coverage in expectation is the list fraction. The hindsight ceiling ranks actual future hours and is unavailable to a planner.

| Week starting | Last 7 days, all | Last 7 days, partial | Last 28 days, partial | Local 28-day rule | Central model |
|---|---:|---:|---:|---:|---:|
| 29 May | 14.15% | 16.32% | 17.10% | 16.75% | 18.52% |
| 5 Jun | 12.65% | 14.76% | 15.68% | 15.34% | 16.76% |
| 12 Jun | 14.04% | 15.33% | 16.46% | 16.33% | 17.55% |
| 19 Jun | 13.77% | 15.32% | 15.70% | 15.57% | 16.86% |
| 26 Jun | 14.06% | 14.79% | 15.01% | 14.93% | 16.07% |

The first four rows selected the 28-day rule on average. The last row compares it with the fixed model. The final-week mean absolute error of predicted partial hours was 9.07 per pair for the model, 9.67 for the 28-day rule and 11.50 for the previous week. The ranking decision uses coverage, not count error.

## Statistical review and decision record

Each interval uses the 2.5th and 97.5th percentiles from 2,000 paired draws. Within one draw, resample all 898 stores with replacement and aggregate the selected-hour difference over the resampled exposure. Repeat separately over 865 products. This preserves pairing within the sampled dimension. It cannot simultaneously address crossed dependence, shared city shocks, temporal drift, refitting or selection of the best rule. The intervals are sensitivity checks, not independent replications or adjusted tests across many outcomes.

| Hypothesis | Evidence against alternatives | Decision |
|---|---|---|
| H1 · Is last week’s partial count reliably better than the full count for targeting partial flags? | Positive in each week. Final difference +0.72 points. Store range +0.25 to +1.19, product range −2.56 to +3.71. | Inconclusive under the two-cluster rule. Retain a separate full-day queue. |
| H2 · Is the model gain large and reliable enough? | Final central difference +1.06 points. Store range +0.70 to +1.42, product range −0.23 to +2.42. | Inconclusive. Test the model in parallel. |
| H3 · Can local quotas preserve coverage within one point? | Development mean cost 0.24 points. Final cost 0.077. Store range −0.33 to +0.50, product range −0.29 to +0.45. | Supported at 5,000 reviews in this sample. Pilot local ranking. |
| H4 · Does excluding flagged history improve sales accuracy? | All-day WAPE rose by 1.60 points. Store range +1.46 to +1.74, product range +0.64 to +2.45. Clear-day difference +0.37 with product range −0.71 to +1.44. | Reject blanket exclusion for recorded sales. No conclusion on latent demand. |

**Sensitivity.** Even perfect foresight puts only 43.45% of target hours in the top 20% of pairs. Dropping flagged slots with simultaneous sales leaves a model advantage of 15.76% versus 14.63%. On the last six hours alone it is 15.78% versus 14.74%. If the target includes full-day outages, the previous week’s total flags cover 17.99%, above the model’s 13.91%. That reversal makes objective choice a business decision.

**Product and store mix.** The gain was positive in six of seven management groups and 15 of 18 cities. Group 0 lost 86 hours of coverage. Removing one product at a time yielded gains of 0.78–1.31 points. The fixed lists overlap on 3,463 pairs. Ascending and descending tie orders give the 28-day rule 122,115 and 122,017 hours respectively. Neither exceeds the model’s 130,736.

For the exploratory check, split pairs by their prior 28 days of normalized window sales at 18.7. The low group includes ties. Its model gain is 8,180 hours. Holding the rule’s slot counts fixed in both groups leaves a gain of 8,667. The effect is not explained by reallocating slots alone. Weighting flag counts by prior sales cuts the gap to 0.51 points. These weights cannot identify willingness to buy or margin. Store-size groups use the median of 50 sampled products per store.

**Sales baseline.** For each upcoming weekday, forecast from the four corresponding historical days. The alternative drops days with any flags. It falls back to the simple mean if all four are flagged. WAPE pools absolute errors before dividing by sales. Bias uses signed forecast minus actual. The estimate is unstable on full-flag days with tiny observed volume. Do not interpret that slice as demand error. One week of results cannot support annual forecasts.

## Three critical review passes

- **Senior data scientist.** The raw totals concealed a mismatch between the 24-hour sales measure and a 16-hour status field. I aligned forecast windows, kept the original zero-sales diagnostic separate, checked alternate targets and tested that future values cannot alter features. I reported the adverse product interval instead of relying on store precision.
- **Head of Data.** A central coverage gain alone could be impractical. I compared identical budgets under store quotas, checked the volume mix, identified the full-outage reversal and required waste and contribution guardrails. The next action is a buyer-led pilot, with no automated order change.
- **Hiring manager.** A model score would obscure the actual choice. The homepage and article now lead with stores reached at fixed workload. The interactive list comparison shows both scope and limits. Technical notes and the notebook keep the checks available without requiring a recruiter to interpret code.

## Implementation and evaluation

The [case study](../../src/content/projects/2026-12-19-fresh-retail-stockouts.md) assigns operations, supply planning and finance to separate stages. Compare verified availability against usual practice. Before randomization, define eligible listing-hours and count unavailable minutes independently of model flags. Retain full-day exceptions in that denominator to prevent a shift into prolonged outages from appearing successful.

Measure baseline variation by store and week, identify shared distribution centers and randomize clusters where transfers create spillovers. Predefine a minimum worthwhile gain, sample size, study horizon and maximum acceptable changes in waste and staff time. Analyze all assigned stores, including noncompliance, with uncertainty at the randomization level. Calculate net contribution using actual margins less additional spoilage, markdowns, handling and review cost. Avoid counting a cost twice.

Advance only when the confidence bounds support better availability and positive net contribution without guardrail breaches. Otherwise keep the existing process, investigate causes and repeat with a fresh window. No trial data, inventory ledger, intervention costs or verified financial outcome is included.
