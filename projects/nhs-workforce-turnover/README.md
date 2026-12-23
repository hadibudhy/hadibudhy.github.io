# NHS Workforce Turnover & Organization Benchmarking

Reproducible analysis of NHS England Hospital and Community Health Services (HCHS) workforce turnover (`2009-10` to `2025-26`) and organization-level benchmarking (`2025-26`).

## Local Reproduction

Ensure the pinned archives exist in `analysis_data/portfolio-sources/` (`nhs-turnover.zip`, `nhs-benchmark.zip`, `sources.json`), then run:

```bash
python projects/nhs-workforce-turnover/analyze.py
python projects/nhs-workforce-turnover/check.py
python projects/nhs-workforce-turnover/publish.py
python -m pytest analytics/tests/test_nhs_workforce_turnover.py -q
```
