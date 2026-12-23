# Zambia Handwashing Facility Randomized Pricing Experiment

Reproducible experimental pricing analysis of the LSHTM Data Compass Zambia dataset (`Phase 2` primary, `n = 160`; `Phase 1` context, `n = 60`, CC BY 4.0).

## Local Reproduction

Ensure `zambia-phase1.csv`, `zambia-phase2.csv`, and `sources.json` are present in `analysis_data/portfolio-sources/`, then run:

```bash
python projects/zambia-pricing-experiment/analyze.py
python projects/zambia-pricing-experiment/check.py
python projects/zambia-pricing-experiment/publish.py
python -m pytest analytics/tests/test_zambia_pricing_experiment.py -q
```
