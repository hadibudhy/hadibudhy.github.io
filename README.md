# Hadi Budhy Data Portfolio

[![CI status](https://github.com/hadibudhy/hadibudhy.github.io/actions/workflows/nextjs.yml/badge.svg?branch=master)](https://github.com/hadibudhy/hadibudhy.github.io/actions/workflows/nextjs.yml)

My independent projects span data engineering, business intelligence, experimentation and data science. I use public data and synthetic examples to test pipelines, build reporting tables, compare models and explain business decisions. The site is built with Next.js App Router, TypeScript, Tailwind CSS, and Markdown case studies.

## Featured healthcare study

[Emergency department planning](projects/emergency-care/README.md) compares changes in the number and duration of unplanned visits across 30 Scottish sites. The [case study](src/content/projects/2026-12-20-emergency-care.md) includes three wait thresholds and a four-week forecasting backtest.

## Featured supply-chain study

[FreshRetailNet-50K](projects/fresh-retail/README.md) compares central and local review lists, a boosted forecast and four simple ranking rules on 50,000 store–product pairs. The [study](src/content/projects/2026-12-19-fresh-retail-stockouts.md) distinguishes historical coverage from prevented stockouts. The [review notebook](projects/fresh-retail/review.ipynb) rechecks the published results without requiring raw files.

## Architecture

```mermaid
flowchart LR
  source[Public source snapshots]
  source --> loaders[Python loaders]
  loaders --> raw[DuckDB raw tables]
  raw --> models[dbt staging, intermediate, and marts]

  source --> analysis[Python analysis and chart scripts]
  analysis --> charts[Chart files in public/images]
  source --> manifests[Evidence manifests with source metadata and hashes]
  charts --> manifests

  seeds[Committed CI seed data] --> dbtci[dbt seed, build, and tests]
  pytest[pytest loader contracts with temporary fixtures]
  manifests --> verify[Published-evidence verifier]
  pytest --> actions[GitHub Actions]
  dbtci --> actions
  verify --> actions
  actions --> export[Next.js static export in out/]
  export --> pages[GitHub Pages]
```

Local runs use downloaded public snapshots. Pytest creates temporary fixtures; dbt seed/build uses committed CI data. Python analysis scripts create chart assets separately from the dbt build. Checked-in evidence manifests record source metadata and hashes, and list chart artifacts and their hashes.

## Reproduce the Product Event model

This rebuilds the full-data DuckDB and dbt model outputs. The raw download stays outside Git.

```bash
python -m pip install -r analytics/requirements.txt
mkdir -p analysis_data/product-events
curl -L --fail \
  https://data.rees46.com/datasets/electronics-events/electronics-events.csv.gz \
  -o analysis_data/product-events/electronics-events.csv.gz

cd analytics
python load_rees46.py \
  --source ../analysis_data/product-events/electronics-events.csv.gz \
  --database target/ae_product.duckdb
dbt build --project-dir . --profiles-dir . \
  --select +fct_product_funnel +mart_event_quality --full-refresh
```

The [published evidence manifest](public/data/evidence/product-event-foundation.json) records the REES46 snapshot SHA-256 as `cbcbedc28c39a6b2add493bbbd9f71c061ad9d84087b85e64c442e4d47f418e7`. With that snapshot, the marts should report `source_rows = 885129`, `missing_session_rows = 165`, and `sum(purchase_sessions) = 20699`. You can inspect those outputs with:

```sql
select source_rows, missing_session_rows from mart_event_quality;
select sum(purchase_sessions) from fct_product_funnel;
```

The funnel uses the user ID and session ID pair as its session key. The CI seed is smaller and tests the model contract; it does not reproduce the full-data counts shown in the case study.

## What CI verifies

The workflow in `.github/workflows/nextjs.yml` installs the analytics dependencies, tests the loaders, published arithmetic and ComplaintFlow service, builds dbt models and tests from committed CI seeds, verifies published evidence, lints the site, and builds the static export.

`scripts/verify_published_evidence.py` checks that published studies have valid manifests, required source/provenance fields, matching artifact lists, present chart files, and matching chart hashes. The [published-result tests](analytics/tests/) check the arithmetic for all 17 studies. CI does not redownload every raw source or recalculate every published case-study result. The manifests retain source hashes and evidence boundaries so readers can see the source snapshot and limits behind each result.

## Develop locally

```bash
npm ci
npm run dev
```

Run the main checks from the repository root. Install the analytics dependencies first.

```bash
python -m pytest analytics/tests -q
(cd ai_engineering/complaintflow && python -m pytest -q)
python scripts/check_event_replay.py
python scripts/verify_published_evidence.py
npm run lint
npx tsc --noEmit --incremental false
npm run build
```

The production build writes the static site to `out/`. GitHub Actions uploads that directory to GitHub Pages after the checks pass.

## Classify a study

The [project library plan](docs/project-library-plan.md) records the decisions behind the two filters. Use the IDs in [project-taxonomy.json](src/lib/project-taxonomy.json) in each published Markdown file. Set both lists in YAML block format. For example, a study about a pipeline for product metrics can include these fields.

```yaml
capabilities:
  - data-engineering
  - analytics-engineering
domains:
  - product-growth
```

Put the main capability and domain first. Each project card shows that pair until a visitor chooses a matching filter. The study links to all its capabilities and domains. Keep the individual tools in `tags`.

Opening `/projects/?capability=data-science&domain=risk-fraud` selects both filters. Each choice narrows the results and updates the counts in the other menu. The static export includes all studies before JavaScript applies the selections.

## Review the published results

The [audit report](docs/portfolio-audit.md) maps each study to its added analysis, validation and remaining uncertainty. The site uses Markdown under `src/content/projects`. A published project supplies a unique `caseId`, an evidence manifest, at least three verified visuals, a problem, a result, capability and domain lists, a code path, a short `decision` for the card, a recommendation and technical notes.

For local checks with full snapshots, use Python 3.11 and the analytics requirements. Additional analysis dependencies include Matplotlib, openpyxl, requests and statsmodels. The project directories document the model-specific packages. The raw files stay outside Git.

```bash
python scripts/recheck_sources.py retail events coverage mobility finance
python scripts/recheck_sources.py retail --write-retail
python scripts/generate_portfolio_visuals.py --published
```

The first command checks existing local sources. The second regenerates the monthly chart and the equal-capacity customer comparison. The third regenerates SVGs referenced in case files. Review any changed numbers or graphics before updating their recorded hashes.

To exercise the exported site after a production build, install Python Playwright and its Chromium browser. The test loads axe-core from the npm installation.

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/test_export.py
```
