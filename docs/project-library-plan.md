# Project library implementation plan

## Goal and scope

Help a hiring manager answer two questions in the same library. Which technical work can Hadi demonstrate? Which business problems has he examined? Keep the homepage focused on end-to-end data work and the case pages focused on a decision.

The library had 13 published projects at planning time. Each card uses one discipline even when the code and analysis demonstrate several capabilities. The Markdown also has separate category and track fields that can disagree with the card. Replace these overlapping classifications with two lists per study. Keep method and tool tags separate.

This change preserves the four featured studies, current order, URLs, evidence files, calculations, charts and interview contacts. Do not add a résumé or publish private review material. Use the existing Next.js static export. No database, search service or additional client library is needed.

## Classification rules

- A capability requires visible code, analysis or an artifact. Loading a CSV alone does not establish data engineering. A recommendation to run an experiment does not establish that it ran.
- A domain describes the decision and who would use it. An employment scam detector concerns fraud screening. It cannot establish experience in workforce or employee analytics.
- Put the strongest capability and domain first. A second label requires separate evidence. A project can match several filters but contributes at most once to any total.
- Only offer choices with at least one published study. Use Operations and Public policy & education for the current coverage. Avoid implying supply-chain optimization or clinical expertise.
- Keep the existing scope of each result. The complaint routing prototype uses a local keyword provider and a synthetic fixture. It illustrates automation and evaluation without a measured gain from a hosted model.

## Project-by-project mapping

| Study | Technical capabilities, primary first | Business domains, primary first | Supporting work |
|---|---|---|---|
| Event pipeline | Data engineering, Analytics engineering, Data analytics | Product & growth | Source loader, snapshot replay, dbt marts and ordered funnel definitions |
| Job-post fraud | Data science | Risk & fraud, Operations | Classifier comparison, validation threshold and human review capacity |
| Retail accounts | Business intelligence, Data analytics | Marketing & customer, Finance & commercial | Monthly dashboard, account ranking and later sales coverage |
| Ad assignment | Data analytics | Marketing & customer, Product & growth | Randomized holdout, confidence interval, power and spending scenarios |
| Financial reporting | Analytics engineering, Data engineering, Business intelligence | Finance & commercial | SEC loader, SQL period reconciliation and management reporting |
| OTTO recommendations | Data science, Data engineering | Product & growth | Streaming event processing, time split and candidate retrieval evaluation |
| Amazon search | Data science, Data analytics | Product & growth | Field-weight tuning, ranking and paired bootstrap checks |
| Complaint monitoring | Business intelligence, Data engineering, Data analytics | Marketing & customer, Operations | Monthly API ingestion, reconciliation, issue mix and response coding |
| ComplaintFlow | Applied AI & automation | Operations, Marketing & customer | Local routing, retrieval, evidence checks and human escalation |
| College earnings coverage | Business intelligence, Data analytics | Public policy & education | Branch deduplication, reporting coverage and field mix sensitivity |
| County hazards | Data analytics, Business intelligence | Risk & fraud, Operations | Geographic joins, exposure denominators and review priorities |
| Ride-hail incentives | Data analytics | Operations, Product & growth | Reconciled time buckets, driver proxies and limits of a shortage claim |
| Congestion pricing | Data analytics | Public policy & education, Operations | Pre-policy gap, alternate windows and interpretation limits |

## Delivery order

| Priority | Work | Effort | Main risk | Acceptance test |
|---|---|---|---|---|
| P0 | Define stable IDs, visible labels and required Markdown lists. Migrate all 13 studies. | Medium | Project omissions or unsupported labels | Fail the build on empty, unknown or repeated labels. Verify all manifests and all routes. |
| P1 | Add separate capability and domain controls, result counts and a reset action. | Medium | Double counting and misleading combinations | Both selections must match. Show each study once in editorial order. Show a clear recovery path for zero matches. |
| P1 | Make filtered views shareable and support browser navigation. | Medium | Filters disappear after refresh or Back | Use query parameters on the existing route. Restore the selection on reload, Back and Forward. Ignore unrecognized values. |
| P1 | Show each card’s matching labels. Link each study to the library by each of its classifications. | Small | A secondary match looks unrelated | A finance search filtered to Data engineering shows the SEC study with the matching capability. Case links open the intended view. |
| P2 | Check accessibility, responsive layouts and existing interactions. Update maintenance instructions. | Medium | Long names wrap, obscure controls or break assistive navigation | Test all combinations, counts, keyboard, touch, narrow screens, legacy URLs, chart controls, accessibility scans and résumé absence. |

## Interaction contract

1. Opening `/projects/` shows all published studies. The static HTML contains the library even before JavaScript runs.
2. Choose at most one value per dimension. A case matches when it contains the chosen capability and the chosen domain. An unselected dimension places no restriction.
3. Display the number of unique results. Each option count reflects the other active filter. The selected values remain visible. An empty intersection offers a reset.
4. Keep selections in the URL. For example, `/projects/?capability=data-science&domain=risk-fraud` should return the job-post classifier. A single-dimension link such as `/projects/?domain=finance-commercial` should return retail accounts and financial reporting.
5. Preserve the existing canonical library URL and sitemap. Direct case links still work. A case offers links to all related capabilities and domains.

## Verification and release

Run `python scripts/verify_published_evidence.py`, `npm run lint`, `npm run build`, `npx tsc --noEmit --incremental false` and `python scripts/test_export.py`. Compare rendered results to the classifications across all permutations. Check 320, 390, 768, 1024 and 1440 pixel layouts. Inspect desktop and phone screenshots, including long labels and empty results. Keep the work local for review.

## Update · FreshRetailNet-50K

The [stockout review study](../projects/fresh-retail/README.md) adds a fourteenth case and activates Supply chain alongside Operations. It covers data science, data analytics, data engineering and business intelligence. Inventory optimization remains open because costs, deliveries and verified balances are unavailable.

## Update · Emergency care

[Emergency department planning](../projects/emergency-care/README.md) adds a fifteenth study and activates Healthcare alongside Operations. The project covers demand and duration planning. Staffing optimization would need additional operational records.

## Next studies, in priority order

These are potential studies. No result or project count is attributed to them.

1. **Operations and supply chain.** Choose replenishment policies using historical demand, lead times and stock availability. Compare a seasonal baseline with a forecast on rolling windows. Measure stockouts, holding cost and forecast errors. Require inventory history before interpreting sales as demand.
2. **People and HR.** Use an appropriate anonymized or synthetic workforce dataset. Compare aggregate exit rates at equal time at risk. Check tenure mix, minimum group sizes and uncertainty. Keep the decision at the program level and avoid individual employment recommendations.
3. **Healthcare and public policy follow-up.** Study appointment access with properly licensed, de-identified data. Compare waiting times by service and reporting coverage. Account for case mix and missing appointments before proposing scheduling changes.
4. **Pricing and financial planning.** Test demand and margin scenarios with price, units, costs and promotion history. Separate descriptive associations from causal price effects. Compare forecasts with a simple baseline over subsequent periods.

Add a new category only with a completed case, an inspectable source, reproducible measures, a decision owner, a stated limitation and an evaluation plan.
