---
title: "Where should a continuity review start?"
date: 2026-10-12
categories: [business decision analytics, operations]
tags: ["Python","pandas","Geographic joins"]
excerpt: "In 179 higher-risk counties, the share of tracked establishments ranged from 46.2% in manufacturing to 52.4% in accommodation and food services."
problem: "A multisite operator cannot review every facility at once. I tested how the priority list changes with the industry footprint, hazard and threshold."
result: "In 179 higher-risk counties, the share of tracked establishments ranged from 46.2% in manufacturing to 52.4% in accommodation and food services."
decision: "Screen sites for inland flooding before allocating mitigation funds."
featured: false
published: true
kind: completed
artifactLabel: Business intelligence
codePath: blob/master/scripts/generate_two_new_business_analyses.py
primaryTrack: product-analytics
displayOrder: 11
caseId: business-network-hazard-screen
evidenceManifest: /data/evidence/business-network-hazard-screen.json
evidenceVisuals:
  - /images/business-risk-rating-establishment-share.png
  - /images/business-risk-hazard-exposure.png
  - /images/business-risk-priority-counties.png
header:
  teaser: /images/business-risk-rating-establishment-share.png
---

## Choose a threshold before choosing locations

I joined [2023 County Business Patterns](https://www.census.gov/data/datasets/2023/econ/cbp/2023-cbp.html) to [FEMA’s National Risk Index](https://services.arcgis.com/XG15cJAlne2vxtgt/arcgis/rest/services/National_Risk_Index_Counties/FeatureServer/0), version 1.20 from December 2025. County establishment counts represent local business activity. They cannot tell us where a particular operator has sites.

I first counted establishments in counties rated **Relatively High or Very High** for composite risk. I then tested a broader rule, the top quarter of matched county scores within each sector.

| Sector | Establishments in higher categories | All matched | Higher categories | Top quarter |
|---|---:|---:|---:|---:|
| Retail | 504,642 | 1,043,104 | 48.4% | 79.5% |
| Accommodation and food | 410,822 | 784,735 | 52.4% | 82.1% |
| Manufacturing | 131,363 | 284,156 | 46.2% | 75.8% |

![The two highest composite categories covered about half the establishments in each sector. The broader rule covered more than three quarters.](/images/business-risk-rating-establishment-share.png)

The broader threshold would put most establishments in scope, limiting its use for triage. Large, dense counties can have both high scores and many businesses. The overlap alone cannot tell us which facilities are most likely to fail.

## The hazard changes the denominator

![Among rated establishments, the share in higher-risk counties ranged from 51.8% to 57.4% for inland floods, 20.7% to 27.3% for hurricanes and 12.6% to 14.5% for wildfire.](/images/business-risk-hazard-exposure.png)

Only 77.1% of retail establishments were in counties with an applicable hurricane rating. The higher categories contained **27.1% of rated retail establishments** but **20.9% of all matched retail establishments**. The rest include unrated and inapplicable counties. Treating them as low risk would distort the comparison.

![Los Angeles County had 28,998 retail, 25,110 accommodation and food-service, and 10,122 manufacturing establishments. Its composite score was 100.](/images/business-risk-priority-counties.png)

## Recommendation

Use the two higher categories for an initial review and screen inland flooding separately. Have operations map actual sites, essential suppliers and transport dependencies before selecting locations. Include a sample below the cutoff to check for missed critical facilities.

At the next continuity exercise, compare site-level findings per review and recovery times against the existing plan. Expand the screen only if it identifies more actionable gaps without overlooking essential sites. County scores cannot estimate downtime, avoided losses or returns on mitigation.

## Technical notes

I combined non-overlapping NAICS codes 44 and 45 for retail, 72 for accommodation and food services, and 31–33 for manufacturing. I excluded unknown county codes and checked one-to-one county joins within each sector. All 9,095 county-sector rows had a composite score. The sources describe different years.

For each hazard I summed establishments in the two highest categories and divided by establishments with an applicable rating. The [reproduction check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) verifies both source hashes and compares the regenerated sector summaries with the published record.
