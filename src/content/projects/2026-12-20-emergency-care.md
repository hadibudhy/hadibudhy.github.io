---
title: "Why did more emergency visits exceed four hours?"
date: 2026-12-20
capabilities:
  - data-analytics
  - business-intelligence
  - data-science
domains:
  - healthcare
  - operations
tags: ["Python", "Time series", "Workload planning"]
excerpt: "An analysis of 30 Scottish emergency departments separates rising attendance from changes in delay rates and tests four-week forecasts."
problem: "A planning team needs to anticipate long visits four weeks at a time. Would a better count of incoming patients be enough, or should the team also track how the share of long visits changes at each site?"
result: "Across 30 Scottish emergency departments, 52,226 more unplanned visits exceeded four hours. Higher within-site delay rates accounted for 73% of the increase."
decision: "Track arrival volume and delay rates separately. Compare two forecasting windows before switching planning rules."
featured: true
published: true
caseId: emergency-care
kind: flagship
codePath: tree/master/projects/emergency-care
displayOrder: -1
evidenceManifest: /data/evidence/emergency-care.json
evidenceVisuals:
  - /images/emergency-care-bands.png
  - /images/emergency-care-drivers.png
  - /images/emergency-care-forecast.png
header:
  teaser: /images/emergency-care-drivers.png
---

## More people arrived, but long visits grew faster

I compared two consecutive 52-week periods ending 7 December 2025 and 6 December 2026. Unplanned attendances rose **2.7%**, from 1,363,284 to 1,399,716. Visits exceeding four hours rose **10.6%**, from 493,680 to 545,906. Their share rose from 36.2% to 39.0%.

The published thresholds overlap. To understand where the increase occurred, I subtracted longer waits from shorter ones. Of the 52,226 additional visits over four hours, **32,134 exceeded eight hours**. That is 61.5% of the increase.

![The increase splits into 20,092 additional visits over four through eight hours, 15,545 over eight through twelve and 16,589 over twelve.](/images/emergency-care-bands.png)

## Which part of the increase tracks volume?

At each site, the number of long visits equals attendances multiplied by the fraction lasting more than four hours. I split the change into two parts. I valued each change in volume at the site's average delay rate across both periods. I valued each rate change at its average attendance volume.

The volume component accounted for about **14,099** extra long visits. The rate component accounted for **38,127**. Rates increased at 24 of the 30 sites, including 12 in each half of the prior-year attendance distribution. A few large sites alone cannot explain the direction of change.

![Within-site rate changes accounted for 73.0% of the increase over four hours, 83.9% over eight and 86.4% over twelve. Each threshold has its own denominator.](/images/emergency-care-drivers.png)

This decomposition tells planners which measure changed. It cannot explain why. Case mix, inpatient bed availability, discharge timing and recording changes could all affect the rate. The source contains no linked staffing or bed records.

## Should the team use a shorter forecasting window?

I forecast four weeks of over-four-hour visits for each site, leaving a two-week gap for reporting. I compared last year’s corresponding period with two rules that used the same recent attendance estimate. One used the previous 52 weeks of delay rates. The other used eight weeks.

![The 52-week rate had the lower error in the first year, 10.19% versus 10.78%. In the second year the eight-week rate led, 9.87% versus 10.51%.](/images/emergency-care-forecast.png)

In the second year, the shorter window improved absolute error at **17 of 30 sites** and in **8 of 13 periods**. Its 0.63 percentage point advantage had a paired site-bootstrap interval ranging from a 1.61-point improvement to a 0.51-point deterioration. Neither rule won consistently.

I also gave the annual-rate rule the actual future attendance counts as a diagnostic. Its second-year error fell to 9.81%. Even perfect attendance information left substantial uncertainty about long visits. Planners cannot use this hindsight calculation as a forecast.

## Recommendation

**Keep both volume and duration on the operations dashboard.** Report the number and percentage exceeding each threshold. Give the over-eight-hour group a separate review because it accounted for most of the growth in long visits.

1. **Validate local data.** For the next four weeks, site analysts should check reporting completeness and reconcile the attendance categories. Collect staffing hours, arrival mix and bed-flow measures at the same sites and dates.
2. **Run both forecasts in parallel.** Keep time-stamped extracts as they become available. Compare the rules with the existing plan across a full seasonal cycle. Record absolute errors, bias and underprediction during peak weeks.
3. **Set the decision rule before rollout.** Agree on the smallest useful error improvement with operations. Switch only if the gain persists across site sizes without worsening severe-delay forecasts or peak underprediction.

The analysis supports a planning trial. It cannot determine a safe staffing level or establish that a change would reduce waiting times.

## Technical notes

**Source.** [Public Health Scotland’s weekly A&E release](https://www.opendata.nhs.scot/dataset/weekly-accident-and-emergency-activity-and-waiting-times) covers major emergency departments. I used the December 2026 snapshot under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Counts refer to attendances. A person can attend more than once.

**Cohort.** The raw file has 43,904 rows across 616 weeks. Planned activity entered the reporting series retrospectively. I kept only Unplanned and excluded the combined All category throughout. A repeated unplanned site-week key on 3 May 2015 falls outside the analysis. All 30 sites in the recent window had a unique observation in each of 158 weeks, giving 4,740 rows. The four-hour totals reconcile, and longer thresholds are nested.

**Estimation.** Each year has 13 non-overlapping forecast periods. Site forecasts use only data before the reporting gap. The primary error is total absolute site-period error divided by total observed long visits. I resampled 30 sites with replacement 4,000 times, retaining each site’s paired series. This interval is conditional on these dates and cannot capture shocks shared across sites. Revised extracts may differ from what planners originally saw.

**Robustness.** The shorter rate won in both site-size groups in the final year. Increasing the reporting gap to four weeks narrowed the gain to 0.44 points. A 13-week window gave 9.50% error in the final year. Treat that result as exploratory until it is tested on fresh data.

**Hypotheses.** The rate contribution exceeded the volume contribution at all three thresholds. The case for replacing the annual rate remains inconclusive. The hypothetical claim that the recent rule would beat the annual rate even with perfect attendance information failed in both periods.

[Analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/emergency-care/PLAN.md) · [Reproduction instructions](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/emergency-care) · [All aggregate results](/data/emergency-care-metrics.json)
