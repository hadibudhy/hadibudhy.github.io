---
title: "What changed in credit report complaints?"
date: 2026-11-07
categories: [customer operations, product analytics]
tags: ["Python","API aggregation","KPI monitoring"]
excerpt: "TransUnion’s published complaints rose 58.0% across comparable nine-month windows. Incorrect report information accounted for 405,137 of the 669,000 additional complaints."
problem: "Which part of the support queue should operations investigate first? I separated complaint volume, issue mix and response coding for one company and product."
result: "TransUnion’s published complaints rose 58.0% across comparable nine-month windows. Incorrect report information accounted for 405,137 of the 669,000 additional complaints."
featured: false
published: true
kind: completed
artifactLabel: Business intelligence
codePath: tree/master/projects/growth-analytics/06-cfpb-complaint-monitoring
caseId: cfpb-complaint-monitoring
primaryTrack: product-analytics
secondaryTracks: []
displayOrder: 7
evidenceManifest: /data/evidence/cfpb-complaint-monitoring.json
evidenceVisuals:
  - /images/cfpb-transunion-monthly-volume.png
  - /images/cfpb-transunion-issue-mix.png
  - /images/cfpb-transunion-response-mix.png
header:
  teaser: /images/cfpb-transunion-monthly-volume.png
---

## A different baseline changes the headline

The [CFPB database](https://www.consumerfinance.gov/data-research/consumer-complaints/) recorded 3,440,308 complaints for TransUnion Intermediate Holdings, Inc. in the credit reporting or other personal consumer reports category from January 2025 through September 2026.

January 2025 had 115,860 complaints and September 2026 had 219,349. That **89.3%** difference compares two single months. To reduce dependence on endpoints and seasonal mix, I compared January through September of each year. Volume rose **58.0%**. Both comparisons show a substantial increase, but the second uses the same calendar months.

![The monthly count rose from 155,043 in February 2026 to 203,512 in March. Counts remained above 210,000 from April through September.](/images/cfpb-transunion-monthly-volume.png)

## Which issue accounts for the increase?

I decomposed the change into complaints about incorrect information and all other issues. Incorrect information contributed **60.6%** of the matched-period increase. The remaining categories added 263,863 complaints combined. These are submitted issues and cannot establish whether a report contained an error.

![Across 21 months, incorrect information accounted for 59.0%, improper use for 22.5%, and investigations of existing problems for 18.1%.](/images/cfpb-transunion-issue-mix.png)

### A separate change in response coding

The share coded “Closed with explanation” moved from **17.5% in June 2025** to 26.8% in July and 67.3% in August. The shift preceded the March 2026 jump. Coding practice, case mix or workflow could have changed independently of volume.

![Explanation codes made up 16.8% of responses in the first half of 2025 and 58.6% in January–September 2026. A code alone cannot establish resolution quality.](/images/cfpb-transunion-response-mix.png)

Every record had a timely-response flag of “Yes”, so this field cannot distinguish queues. The public dataset is selective. Without customer counts, complaint volume cannot measure the risk per customer.

## Recommendation

Have operations reconcile the March increase against internal cases per active account. Audit a sample of records on either side of the July–August shift for coding changes. Review incorrect-information cases first. At the next monthly review, expand investigation only if internal complaint rates or repeat contacts also rose. Check resolution time and reopen rates before reallocating staff.

## Technical notes

I used [monthly aggregates](/data/cfpb-complaint-monitoring-metrics.json) from the November 2026 snapshot, ending in September to allow for publication lag. Each month’s issue, company response and timeliness counts reconcile separately to its total. No consumer narratives are needed.

The [source script](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/growth-analytics/06-cfpb-complaint-monitoring/src/analyze.py) checks the API index across queries. A new API pull may change history. The portfolio uses the stored monthly counts for the matched-period check.
