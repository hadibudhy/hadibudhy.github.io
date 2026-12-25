---
title: "Which college programs can we compare?"
date: 2026-10-12
capabilities:
  - business-intelligence
  - data-analytics
domains:
  - public-policy
tags: ["Python","pandas","Data quality"]
excerpt: "Only 37.6% of US bachelor's program records report median earnings—and public programs remain more than twice as likely to report as private nonprofits even inside identical fields."
problem: "Rankings built only on published graduate earnings silently drop most degrees. Do duplicate branch campuses or different mixes of majors explain the huge reporting gap?"
result: "Only 25,283 of 67,212 US bachelor's programs (37.6%) report four-year earnings. Even across 338 identical fields, median coverage is 37.7% for public programs versus 13.2% for private nonprofits (+20.9 pp median gap)."
decision: "Display reporting coverage beside every earnings comparison, match credential and field, and withhold broad institutional rankings."
featured: false
published: true
caseId: college-program-outcome-coverage
kind: completed
codePath: blob/master/scripts/generate_commercial_energy_and_college_outcomes.py
displayOrder: 10
evidenceManifest: /data/evidence/college-program-outcome-coverage.json
evidenceVisuals:
  - /images/college-scorecard-earnings-coverage-credential.png
  - /images/college-scorecard-earnings-coverage-control.png
  - /images/college-scorecard-branch-deduplication.png
header:
  teaser: /images/college-scorecard-earnings-coverage-credential.png
---

## Why missing earnings distort university rankings

Students, policymakers, and reviewers regularly compare college degrees using federal graduate-earnings tables. When privacy rules hide small cohorts, however, most programs show **no number at all**. Ranking colleges solely on visible rows quietly rewards larger schools and masks what is missing.

Using the June 2026 US **College Scorecard** field-of-study file (`227,980` rows), I checked two foundational questions before comparing any outcomes: how many rows are duplicated across branch campuses, and does a different mix of majors explain why public programs report earnings far more often than private nonprofits?

## Deduplicate branch campuses before counting anything

University systems frequently repeat identical earnings and debt figures across multiple branch campuses. Counting every row treats one system's program as several independent observations. After confirming repeated rows agreed on earnings and debt, I kept one unique record per institution system, four-digit field, and credential (`217,369` records total).

Focusing strictly on **US bachelor's programs** keeps credentials apples-to-apples and removes `3,345` branch repeats—leaving **67,212 distinct programs**.

![Deduplicating branch campuses lowered bachelor's records from 70,557 rows to 67,212 unique programs, preventing multi-branch systems from getting double-counted.](/images/college-scorecard-branch-deduplication.png)

Of those **67,212** bachelor's records, **41,929 (62.4%)** carry a privacy-suppression code (`PS`) and lack a reportable four-year median earnings figure. Only **25,283 (37.6%)** are visible.

![Nearly two-thirds of bachelor's programs (41,929 of 67,212) carry privacy suppression, leaving wide missingness across every credential type.](/images/college-scorecard-earnings-coverage-credential.png)

## Even inside the same 338 majors, public coverage is more than double

At the overall level, **public** bachelor's programs report earnings more than twice as often as **private nonprofit** programs:

| Institution type | Numeric medians | Programs | Coverage |
|---|---:|---:|---:|
| Public | 15,415 | 28,446 | 54.2% |
| Private nonprofit | 9,257 | 37,394 | 24.8% |
| Private for-profit | 611 | 1,372 | 44.5% |

![Public bachelor's programs report four-year earnings at 54.2%—more than double private nonprofits at 24.8%.](/images/college-scorecard-earnings-coverage-control.png)

Could different majors explain that gap (for instance, if public universities offer larger engineering or nursing cohorts)? To test that, I isolated the **338 fields of study** offered by *both* sectors and weighted every field equally.

The coverage gap survived—and showed wide skew across majors:
- **Public programs:** mean **`36.7%`**, **median `37.7%`** (IQR `16.2%–54.5%`; `54` fields at `0%` and `107` at `50%+`).
- **Private nonprofits:** mean **`17.0%`**, **median `13.2%`** (IQR `0.0%–25.0%`; `94` fields at `0%` and just `24` at `50%+`).
- **Both sectors empty:** **`44` shared fields** had `0%` reportable earnings in either group.
- **Field-level gap (public minus nonprofit):** public led in **264 of 338 fields**, with a **median gap of +20.9 pp** (IQR `+3.1` to `+32.7 pp`).

## What this means for policy and program reviews

A "top programs" list built from this file leaves out **three-quarters of private nonprofit bachelor's degrees** and nearly **half of public ones**—even inside the exact same majors. Small programs disappear disproportionately, creating a visibility bias that has nothing to do with teaching quality or graduate success.

## Recommendation

**Publish reporting coverage alongside every earnings comparison and block overall rankings that hide or zero-fill suppressed degrees.**

1. **Compare like with like.** Always group by credential and four-digit field, and show the count of suppressed (`PS`) programs right next to every numeric median.
2. **Audit missingness internally.** For institutional reviews, reconcile suppressed groups against internal enrollment and completion records to see which student cohorts fall below federal privacy thresholds.
3. **Stress-test decisions.** Check whether resource decisions change when underrepresented fields or sectors are excluded or highlighted separately.

## Limitations and takeaway

Federal earnings data covers only federally aided completers who were working and not enrolled during the measurement year. This audit describes *data availability*, not the actual earnings of graduates in suppressed programs, and cannot measure an individual student's return on tuition.

**Key takeaway.** Only `37.6%` of US bachelor's program records show reportable earnings, and the public-vs-nonprofit gap persists (`+20.9 pp` median) across `338` identical majors. Showing *what is missing* must come before ranking *what is visible*.

## Technical notes

**Definitions.** Deduplication keys on `OPEID6`, `CIPCODE`, and `CREDLEV`, preferring the main-campus record for control type. Reportable earnings count numeric `EARN_MDN_4YR` values with zero imputation. See the [College Scorecard documentation](https://collegescorecard.ed.gov/assets/FieldOfStudyDataDocumentation.pdf).

**Verification.** See [snapshot checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/docs/new-public-data-case-notes.md) and the [common-field comparison](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py). Equal field weighting counts small and large majors equally.
