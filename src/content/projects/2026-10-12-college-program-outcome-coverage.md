---
title: "Which college programs can we compare?"
date: 2026-10-12
categories: [business analytics, education]
tags: ["Python","pandas","Data quality"]
excerpt: "Only 25,283 of 67,212 US bachelor’s program records had a reportable earnings median. Public programs had higher coverage even after giving shared fields equal weight."
problem: "A program review based only on published earnings can leave most degrees out. I checked whether duplicate campuses or the mix of fields could explain the coverage gap."
result: "Only 25,283 of 67,212 US bachelor’s program records had a reportable earnings median. Public programs had higher coverage even after giving shared fields equal weight."
decision: "Show coverage beside each earnings comparison and withhold broad rankings."
featured: false
published: true
caseId: college-program-outcome-coverage
kind: completed
artifactLabel: Business intelligence
codePath: blob/master/scripts/generate_commercial_energy_and_college_outcomes.py
primaryTrack: analytics-engineering
displayOrder: 10
evidenceManifest: /data/evidence/college-program-outcome-coverage.json
evidenceVisuals:
  - /images/college-scorecard-earnings-coverage-credential.png
  - /images/college-scorecard-earnings-coverage-control.png
  - /images/college-scorecard-branch-deduplication.png
header:
  teaser: /images/college-scorecard-earnings-coverage-credential.png
---

## Count programs before ranking them

The June 2026 [College Scorecard field-of-study file](https://collegescorecard.ed.gov/data/) contains 227,980 rows. A university system can repeat the same earnings and debt figures across campuses. Treating branches as independent observations would give some systems more weight than others.

I checked that repeated outcomes agreed, then kept one observation per institution system, four-digit field and credential. The full file fell to 217,369 records. I focused on US bachelor’s programs to avoid mixing credentials.

![The bachelor’s comparison fell from 70,557 branch rows to 67,212 distinct records after removing 3,345 repeats.](/images/college-scorecard-branch-deduplication.png)

![Coverage varies by credential. Of the 67,212 bachelor’s records, 41,929 carry the privacy-suppression code PS.](/images/college-scorecard-earnings-coverage-credential.png)

## Could the field mix explain the gap?

| Institution type | Numeric medians | Programs | Coverage |
|---|---:|---:|---:|
| Public | 15,415 | 28,446 | 54.2% |
| Private nonprofit | 9,257 | 37,394 | 24.8% |
| Private for-profit | 611 | 1,372 | 44.5% |

![Public bachelor’s programs were more than twice as likely to have a reportable median as private nonprofit programs in the full comparison.](/images/college-scorecard-earnings-coverage-control.png)

Different institutions offer different fields. I restricted the comparison to the **338 fields** present in both public and private nonprofit systems. I computed each group’s coverage within each field and averaged the fields equally.

The rates fell to **36.7% and 17.0%**, respectively. Public coverage was higher in 264 shared fields. The gap persists under a different weighting rule, although small fields now count as much as large ones. This check says nothing about the earnings of graduates in suppressed programs.

## Recommendation

Publish coverage with each comparison. Start with the same credential and field, display suppressed counts and block any overall ranking that treats unavailable values as zero. For the next program review, have institutional research reconcile these groups against internal enrollment and completion records. Compare conclusions with and without underrepresented groups before committing resources.

## Technical notes

The [technical documentation](https://collegescorecard.ed.gov/assets/FieldOfStudyDataDocumentation.pdf) defines the earnings population. It covers federally aided completers who worked and were not enrolled in the measurement year. These aggregate medians cannot estimate an individual’s return on tuition.

I used `OPEID6`, `CIPCODE` and `CREDLEV` to identify a program. I preferred the main-campus record for control type and counted numeric `EARN_MDN_4YR` values without imputation. See [snapshot checks](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/docs/new-public-data-case-notes.md) and [the common-field comparison](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py).
