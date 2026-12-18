# Portfolio review and delivery plan

## Baseline

The original static export has five general pages, 13 public studies, six redirect pages and a 404 page. The project pages contain 47 illustrations and charts. The repository also contains source loaders, dbt models, standalone analyses, a triage prototype, and historical scripts with no published page. There is no separate dashboard route.

- A recruiter sees a generic process diagram before any work. The experience statement sits below a long diagram on the About page. A hand-maintained index hides three projects and can omit new studies.
- A hiring manager must read repeated summaries to find a decision. The earlier fraud scenario assumes stable prevalence. The campaign comparison calls unequal bands equal. The complaint monitor uses an endpoint comparison across different months.
- A technical reviewer can inspect chart hashes, but the verifier does little arithmetic. The local triage provider calls the baseline. The finance model can select comparative facts from different periods. Mobile readers cannot see inline figures. Some figures mix units, truncate bars or overlap labels.

## Priority order

| Order | Change and acceptance check | Impact | Effort | Risk to check |
|---|---|---|---|---|
| 1 | Recompute published measures, test competing explanations, fix analytical contracts and align figures with results. Compare to source hashes and fixtures. | High | High | Changes to denominators, dates and reported estimates |
| 2 | Lead with experience and a real analysis. Make every published study visible and filterable. Verify routes, evidence and contact paths. | High | Medium | Existing links and mobile access |
| 3 | Replace repeated summaries with case-specific decisions, alternatives, checks and evaluation plans. Keep implementation evidence within reach. | High | High | Implied client work or unobserved impact |
| 4 | Check the exported site, including narrow screens, keyboard navigation, accessibility, legacy URLs and failure pages. | High | Medium | Regression in the static export |

The framework in `D:\agent\ai-analyst\docs\problem-solving-framework.md` guides the review. Each case starts with the decision and tests the assumption most likely to change it. The analysis separates measured results from proposed follow-up. A checksum identifies a snapshot. It cannot validate the inference.

## Implemented changes

The homepage now identifies Hadi Budhy as a data analyst and analytics engineer. It brings forward the existing 5+ years of BI and customer analytics experience. Its retail chart shows sales, orders and distinct customers for 12 complete months. The underlying [monthly totals](../public/data/retail-monthly.json) contain no customer identifiers.

The library uses the published files and supports four discipline filters. The case pages put the decision, finding, source code and evidence near the top. Recommendations stay visible. Readers can expand technical details and inspect each chart on a phone. The static export, existing case URLs, email link, GitHub profile, policy pages and legacy redirects remain available.

## Analysis and evidence

I separated observed outcomes from proposed tests. For each decision, I checked the most consequential ambiguity first. Where categories overlap, the studies state the overlap or separate the denominators. Alternative explanations remain open when the data cannot distinguish them.

| Study | What changed and how it was checked | Decision and remaining limit |
|---|---|---|
| [Product events](../src/content/projects/2026-09-05-product-event-foundation.md) | Rebuilt the full dbt funnel. Of 24,348 sessions with purchases, 20,699 had the ordered path and 20,658 met a same-product rule. | Choose the rule for the intended question. A payment ledger must confirm orders. |
| [Campaign](../src/content/projects/campaign-incrementality.md) | Reran all 13,979,592 records. The assignment difference was 115 conversions per 100,000, with a 95% interval of 108–122. Compared assignment with selected exposure and corrected the band-size claim. | Model the break-even spend with contribution per conversion. A new holdout needs its own cost and outcome data. |
| [Fraud screening](../src/content/projects/2026-05-10-fake-job-detection.md) | Retrained the seeded models. The combined model flagged 130 posts. Text alone flagged 214 and found 26 additional scams in aggregate. Replaced cross-document token counts with per-post prevalence gaps. | Choose a queue policy after measuring capacity and costs. Audit unseen time periods and employers. |
| [ComplaintFlow](../src/content/projects/2026-08-23-complaintflow-ai-triage.md) | Reran 20 synthetic cases. Both paths use the same classifier. Added tests for mismatched playbooks, invalid confidence, fallback attribution and redaction. | Keep a reviewer in control. No live gateway or customer-quality result was measured. |
| [Retail](../src/content/projects/2026-08-15-online-retail-customer-growth.md) | Recomputed eligible lines and froze the top 272 of 2,718 initial buyers. Their share fell from 57.1% to 45.6%. The unrounded change was 11.4 percentage points. | Review concentration and service costs before outreach. Buyer turnover and seasonality remain plausible. |
| [Finance](../src/content/projects/2026-09-05-financial-metrics.md) | Reconciled three 10-Ks to one $245.122B revenue figure. Added a mismatched-period seed and fixed the model to pair facts by period and filing. Verified the FY2023–2025 output. | Inspect changed filings before release. Company margins cannot reveal product drivers. |
| [Complaint monitoring](../src/content/projects/2026-11-07-cfpb-complaint-monitoring.md) | Verified the aggregate digest and all monthly facets. The matched January–September comparison rose 58.0%. Incorrect information contributed 405,137 of 669,000 additional complaints. | Review internal rates and coding. The saved snapshot lacks a customer denominator. |
| [Search](../src/content/projects/2026-11-07-amazon-search-relevance.md) | Recomputed the full US benchmark slice and bootstrap intervals. The full nDCG gain was 0.0017. Top-ten lists gained 264 exact and 14 irrelevant results. | Inspect failure cases before a controlled test. Fixed lists cannot measure retrieval or purchases. |
| [OTTO](../src/content/projects/2026-11-07-otto-session-recommendations.md) | Replayed 216,716,096 events. Pooled hit counts reproduce both scores. Orders account for 74% of the weighted improvement. Cart recall declines across longer-prefix groups. | Compare repeat and discovery performance separately. No impression or sales lift is observable. |
| [College coverage](../src/content/projects/2026-10-12-college-program-outcome-coverage.md) | Rechecked branch agreement and weighted the 338 shared fields equally. Public coverage was 36.7% versus 17.0% at private nonprofits. | Display missingness before comparing outcomes. Suppressed earnings remain unknown. |
| [County hazards](../src/content/projects/2026-10-12-business-network-hazard-screen.md) | Reproduced 9,095 county-sector joins. A high hurricane rating covers 27.1% of rated retail establishments and 20.9% of all matched retail establishments. | Prioritize facility checks. County ratings cannot estimate avoided site losses. |
| [Ride-hail](../src/content/projects/marketplace-supply-demand.md) | Reconciled the hourly and weekday totals to 4,965,012 trips. Recomputed the matched-month driver reversal. Fixed a reporting error in the source script. | Collect requests, waits and supply at the same time and place before a switchback test. |
| [Congestion pricing](../src/content/projects/mta-congestion-pricing-causal-audit.md) | Rebuilt the facility panel. The slope changed from +0.0155 over 314 weeks to −0.0045 over 104. Both 95% HAC intervals include zero. | Withhold attribution. Neither window establishes a valid comparison group. |

## Verification record

- The production export, ESLint, TypeScript and Git whitespace checks passed. The site keeps its existing dependencies and self-hosted fonts.
- 21 analytics tests and 14 ComplaintFlow tests passed. The evidence verifier checked all 13 published manifests. The CI workflow now includes the published arithmetic and service tests.
- dbt completed 57 seeded build steps and 42 steps on the local product and finance snapshots. Staging retained 1,173 form 8-K observations without a filing year. Annual filings still require a filing year.
- The full Criteo, OTTO and Amazon reruns matched the stored results. Amazon and OTTO used hash-checked data from another local checkout. Model comparisons use historical public data. The CFPB recheck used the preserved monthly aggregates. Requerying a changing API would not recreate the same snapshot.
- Chromium checked 18 sitemap pages and the 404 page at 320, 390, 768, 1024 and 1440 pixels. All 47 figures decoded. The test checked 82 distinct local targets and six legacy redirects. It exercised filters, navigation, disclosure panels, skip links and all 36 chart values at two widths. Touch selection and navigation also passed.
- Automated axe-core checks reported no violations under the selected WCAG A and AA rules at 390 and 1440 pixels. They do not certify accessibility. Physical devices and screen readers were outside this run.
- The link review checked repository targets against local files. It also checked public source destinations, including the [TLC monthly reports](https://www.nyc.gov/site/tlc/about/aggregated-reports.page) and [SEC API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). Those two providers restricted direct scripted requests. Their documentation pages were available through the web reader.

## Hiring review

The opening screen answers who Hadi is, what he works on and how to inspect an example. The most useful interview prompts are why the funnel shrinks, why a perfect fixture score is weak evidence, and when a positive campaign result still fails a spending decision.

The strongest remaining gap is verified workplace impact. The portfolio establishes experience from the existing profile and technical judgment from independent projects. No employer-specific savings, deployments or hiring outcomes were inferred. A future workplace case would need permission, a verifiable baseline, Hadi’s contribution and an observed follow-up. A timed review with recruiters could test ten-second comprehension.

The changes are local. Links to newly added code on the repository’s master branch will resolve to the revised work after publication. See the [reproduction instructions](../README.md#review-the-published-results).
