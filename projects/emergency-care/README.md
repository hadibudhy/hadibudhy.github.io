# Emergency care | Can arrival forecasts explain long visits?

**Decision.** Track attendance and duration rates separately. Test a shorter rate window in parallel with the annual window before changing the planning process.

[Case study](../../src/content/projects/2026-12-20-emergency-care.md) · [Analysis plan](PLAN.md) · [Aggregate metrics](../../public/data/emergency-care-metrics.json) · [Evidence](../../public/data/evidence/emergency-care.json)

## Reproduce

The source is Public Health Scotland’s [Weekly A&E Activity and Waiting Times](https://www.opendata.nhs.scot/dataset/weekly-accident-and-emergency-activity-and-waiting-times), supplied under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The publisher updates the data. The [6 December 2026 snapshot](https://www.opendata.nhs.scot/dataset/0d57311a-db66-4eaa-bd6d-cc622b6cbdfa/resource/a5f7ca94-c810-41b5-a7c9-25c18d43e5a4/download/weekly_ae_activity_20261206.csv) must match the SHA-256 in the evidence record. The project derives new comparisons and forecasts from aggregate counts.

Save the CSV as `analysis_data/portfolio-sources/weekly-ae.csv`. Use a separate Python 3.11 environment. Run from the repository root.

```bash
python -m pip install numpy==2.4.6 pandas==3.0.5 duckdb==1.5.4 matplotlib==3.11.0 pytest
python projects/emergency-care/analyze.py
python projects/emergency-care/check.py
python projects/emergency-care/publish.py
python -m pytest analytics/tests/test_emergency_care.py -q
python scripts/verify_published_evidence.py
```

The analysis and publication commands regenerate the committed metrics, graphics and manifest. The charts use the shared portfolio font settings. Check visual output if fonts or platforms change.

## Decision record

**Measurement.** The release contains weekly aggregate attendance counts for major emergency departments. Do not combine the aggregate All category with its component series. The planned-attendance reporting change complicates longitudinal comparisons. The study consistently uses unplanned visits. The source does not cover every minor injury unit or identify unique patients. Duration in the department is distinct from time to first clinical contact.

The extract contains 18,509 unplanned rows. One repeated location-week key for G405H in May 2015 has conflicting counts. I kept both raw rows untouched and excluded that historical period. The 158-week panel ending 6 December 2026 has 30 sites with all dates present. The first 54 weeks supply historical context. The next two 52-week periods contain 390 site-period forecasts each. These are matched lengths, not calendar years.

**Decomposition.** For each site, n denotes attendance and p the fraction above a threshold. The count change is exactly

```text
(n1 − n0) × (p1 + p0)/2  +  (p1 − p0) × (n1 + n0)/2
       volume component             rate component
```

Sum the components across sites. This allocates the interaction equally. The calculation allows attendance growth at higher-rate sites to contribute to the volume component. It cannot separate clinical complexity, bed constraints, data recording or other causes of rate changes.

| Threshold | Earlier | Later | Change | Volume component | Rate component |
|---|---:|---:|---:|---:|---:|
| Over 4h | 493,680 | 545,906 | 52,226 | 14,099 | 38,127 |
| Over 8h | 174,652 | 206,786 | 32,134 | 5,182 | 26,952 |
| Over 12h | 75,915 | 92,504 | 16,589 | 2,262 | 14,327 |

**Forecast test.** For a period starting at t, the last available week is t−3. No inputs come from t−2 onward. This assumes a two-week reporting gap. Forecast the next four weeks as half the previous eight available weeks of arrivals, multiplied by the pooled delay rate over either eight or 52 available weeks. Algebraically the eight-week forecast equals half the past eight weeks of delayed visits. Compare against the corresponding four weeks 52 weeks earlier. The perfect-volume diagnostic uses future arrivals deliberately and is excluded from operational choices.

The error metric sums absolute site-period differences before dividing by observed delayed visits. Bias sums signed forecast minus actual differences instead. Each site bootstrap draw resamples all 13 periods for each chosen site as a block. The 95% percentile interval uses 4,000 draws and seed 2026. The sites are a fixed observed panel. These sensitivity intervals do not establish performance in a future winter or a different healthcare system.

**Review.** The volume-only explanation fails the accounting check. The recent-rate forecast reduces final-year error from 10.51% to 9.87%, but the earlier year goes the other way. Its final bias remains −2.34%. A 13-week window scored 9.50% in the last year only. This is a follow-up candidate. A four-week reporting gap reduced the eight-week advantage to 0.44 points. The annual-rate diagnostic using future volume had slightly lower absolute error than the recent rule in both years, rejecting H3.

**Checks.** DuckDB reconstructs annual components and forecast errors directly from the original CSV using calendar offsets. Altering future and gap rows tests whether model inputs leak outcomes. CI tests the saved aggregates and hashes. The interactive display uses the same file for each of its three overlapping thresholds.

**Follow-up.** Have operations record live forecasts and local constraints prospectively. Compare decisions, costs and peak underprediction against the existing process. A controlled operational evaluation would be necessary to measure intervention effects. No reduction in waits, staffing requirement or financial benefit has been established.
