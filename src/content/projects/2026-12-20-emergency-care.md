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
excerpt: "Across 30 Scottish emergency departments, slower processing inside hospitals—not just higher attendance—drove 73% of the jump in four-hour delays."
problem: "Hospital planners need to anticipate long emergency visits four weeks ahead. Is counting incoming patients enough, or must they also track how delay rates shift at each site?"
result: "Across 30 Scottish emergency departments, 52,226 more unplanned visits exceeded four hours. Higher within-site delay rates accounted for 73% of that rise—and 86% of the rise past twelve hours."
decision: "Track arrival volume and delay rates separately on planning dashboards, and compare two forecasting windows over a full seasonal cycle before switching rules."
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

## Why rising wait times need the right diagnosis

When emergency departments miss their four-hour target more often, planners face two very different remedies. If *more patients* are arriving, the system needs extra triage capacity. If *each patient* is waiting longer, the bottleneck likely sits downstream in staffing, beds, or discharge flow.

Using Public Health Scotland records across **30 major emergency departments**, I compared two consecutive 52-week periods ending 7 December 2025 and 6 December 2026. My goal was to answer two questions: did rising attendance or higher delay rates drive the surge in long visits, and which simple rule forecasts those long visits best four weeks ahead?

## More people arrived, but extreme waits grew fastest

Unplanned attendances rose **2.7%**, from `1,363,284` to `1,399,716`. Yet visits lasting over four hours jumped **10.6%**—from `493,680` to `545,906`—lifting their share from **36.2% to 39.0%**.

Because published thresholds overlap (every 12-hour wait also counts as a 4-hour wait), I subtracted longer thresholds from shorter ones to see *where* the extra delays landed. Of the **52,226** additional visits past four hours, **32,134 exceeded eight hours** (**61.5%** of the entire increase).

![Nearly two-thirds of the 52,226 extra long visits crossed eight hours: 20,092 lasted 4–8 hours, 15,545 lasted 8–12 hours, and 16,589 passed 12 hours.](/images/emergency-care-bands.png)

## Within-site delay rates drove 73% of the surge

For any hospital, long visits equal `attendances × delay rate`. Using a standard two-part decomposition (valuing volume shifts at each site's average delay rate, and rate shifts at its average volume), the picture becomes unmistakable:

- **Higher patient arrivals** accounted for **14,099** extra visits past four hours (**27.0%**).
- **Higher within-site delay rates** accounted for **38,127** extra visits (**73.0%**).

This shift was broad, not skewed by one struggling hospital. Delay rates rose at **24 of the 30 sites**—split evenly (`12` and `12`) between smaller and larger departments. At more severe thresholds, rate changes explained an even bigger share: **83.9%** past eight hours and **86.4%** past twelve hours.

![Higher within-site delay rates explained 73.0% of the rise past four hours, 83.9% past eight hours, and 86.4% past twelve hours.](/images/emergency-care-drivers.png)

## Should planners switch to a shorter forecasting window?

Because delay rates moved so noticeably, I tested whether a more responsive forecast beats a slow annual average. Predicting four weeks ahead (leaving a two-week reporting lag), I compared a **52-week delay rate** against a recent **8-week delay rate** using the same recent attendance estimate.

Neither rule won consistently across both years:
- **Year 1:** The **52-week rate** beat the 8-week rate (**10.19%** vs **10.78%** error).
- **Year 2:** The **8-week rate** edged ahead (**9.87%** vs **10.51%** error), winning at **17 of 30 sites** and **8 of 13 periods**. However, its `0.63 pp` lead spanned from a `1.61 pp` gain to a `0.51 pp` loss under paired site resampling—meaning chance could still explain the flip.

As a diagnostic ceiling, I even gave the 52-week rule *perfect hindsight* on future arrivals. Its Year 2 error dropped only to **9.81%**. Even flawless arrival forecasts leave huge uncertainty unless delay rates are tracked directly.

![The 52-week rate won in Year 1 (10.19% vs 10.78%), while the 8-week rate edged ahead in Year 2 (9.87% vs 10.51%) with wide site-level uncertainty.](/images/emergency-care-forecast.png)

## What this means for hospital planning

Focusing solely on incoming patient volume misses three-quarters of the delay surge—and nearly nine-tenths of extreme 12-hour waits. At the same time, jumping straight to an 8-week forecasting window after one good year risks overreacting to short-term noise. Planners need separate visibility into arrivals and length-of-stay dynamics before changing capacity rules.

## Recommendation

**Track arrival volume and delay rates separately on the operations dashboard, with a dedicated alert track for visits exceeding eight hours.**

1. **Validate local operational context.** Over the next four weeks, site analysts should check reporting completeness and pair attendance counts with staffing hours, arrival mix, and inpatient bed-flow measures on matching dates.
2. **Run both forecasting rules in parallel.** Store time-stamped extracts over a full seasonal cycle and record absolute errors, bias, and peak-week underprediction for both the 52-week and 8-week windows.
3. **Pre-register the switch rule.** Agree with operations on the smallest error reduction worth switching for, and adopt the shorter window only if it beats the baseline across site sizes without hurting peak weeks.

## Limitations and takeaway

This decomposition shows *which* metric moved, not *why*. Case mix, inpatient bed availability, discharge timing, and recording practices all influence delay rates, and this public release contains no linked staffing or bed records. It cannot determine safe staffing levels or prove an intervention lowers waits.

**Key takeaway.** Between 2025 and 2026, Scotland's emergency-wait surge was driven mainly by slower stays inside `24` of `30` departments—not simply more people walking through the door. Track volume and delay rates separately, and test forecast windows across a full year before switching.

## Technical notes

**Source and cohort.** [Public Health Scotland's weekly A&E release](https://www.opendata.nhs.scot/dataset/weekly-accident-and-emergency-activity-and-waiting-times) (December 2026 snapshot, [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)). Counts refer to attendances (one person can attend more than once). I kept only `Unplanned` rows and excluded `All` totals throughout. The raw file holds `43,904` rows across `616` weeks; a repeated unplanned key on 3 May 2015 falls outside the analysis. All `30` recent sites had unique observations across `158` weeks (`4,740` rows).

**Estimation and robustness.** Each year covers `13` non-overlapping four-week forecast periods using only data available before the two-week reporting lag. Primary error divides total absolute site-period error by total observed long visits. Confidence intervals resample `30` sites with replacement `4,000` times (paired series). A four-week reporting gap narrowed the Year 2 gain to `0.44 pp`. An exploratory 13-week window reached `9.50%` error in Year 2 and needs fresh data before adoption.

**Hypothesis review.** Rate contribution exceeded volume at all three thresholds (supported). Replacing the 52-week rule remains inconclusive. The claim that the 8-week rule beats perfect-attendance annual forecasting failed in both years.

[Analysis plan](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/emergency-care/PLAN.md) · [Reproduction instructions](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/emergency-care) · [All aggregate results](/data/emergency-care-metrics.json)
