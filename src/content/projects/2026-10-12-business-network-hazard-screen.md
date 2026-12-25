---
title: "Where should a continuity review start?"
date: 2026-10-12
capabilities:
  - data-analytics
  - business-intelligence
domains:
  - risk-fraud
  - operations
tags: ["Python","pandas","Geographic joins"]
excerpt: "Joining US business counts with FEMA hazard ratings flags 179 higher-risk counties—where inland floods affect over half of rated establishments and the top 10 counties hold ~25–28%."
problem: "A multisite operator cannot audit every location for disaster resilience at once. How does the shortlist change across industries, hazards, and risk thresholds?"
result: "The 179 counties rated Relatively High or Very High held 46.2%–52.4% of tracked establishments—and the top 10 counties alone contained 24.6%–28.2% of that flagged footprint."
decision: "Use the two highest risk tiers to narrow the initial shortlist, screen inland flooding separately, and verify real site dependencies before spending mitigation dollars."
featured: false
published: true
kind: completed
codePath: blob/master/scripts/generate_two_new_business_analyses.py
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

## Why continuity teams need a triage filter

Natural disasters do not hit every facility equally, yet reviewing hundreds of sites at once stalls execution. Operations teams need a transparent first-pass screen that narrows the map to the places most worth inspecting—without confusing *unrated* counties with *safe* ones.

I joined **2023 US County Business Patterns** (establishment counts across retail, hospitality, and manufacturing) to **FEMA's National Risk Index** (version 1.20, December 2025). The goal was to test three questions: how selective are two common risk thresholds, how concentrated is exposure across counties, and how does the specific hazard change the denominator?

## Threshold choice decides whether a screen actually screens

I compared two ways to define a "priority county": FEMA's **two highest categories** (`Relatively High` or `Very High` composite risk, covering **179 counties**) versus a broader **top-quarter cutoff** within each industry.

| Sector | Establishments in higher categories | All matched | Higher categories | Top quarter |
|---|---:|---:|---:|---:|
| Retail | 504,642 | 1,043,104 | 48.4% | 79.5% |
| Accommodation and food | 410,822 | 784,735 | 52.4% | 82.1% |
| Manufacturing | 131,363 | 284,156 | 46.2% | 75.8% |

![FEMA's two highest risk tiers capture roughly half of tracked establishments, whereas a top-quarter cutoff flags 76%–82% and stops working as a filter.](/images/business-risk-rating-establishment-share.png)

The broader top-quarter rule flags roughly four out of five establishments—far too broad for a practical review queue. Even inside the **179 higher-risk counties**, business activity is heavily right-skewed rather than spread evenly:
- **Median vs mean establishments:** Retail `2,030` vs `2,819`; Accommodation & food `1,590` vs `2,295`; Manufacturing `497` vs `734`.
- **Top-county concentration:** Just the **top 10 counties** hold **24.6% to 28.2%** of flagged establishments (**41.8% to 45.7%** in the top 25).

## One hazard changes the denominator completely

Composite risk scores blend many threats together. Splitting exposure by individual hazard shows **inland river flooding** touches far more rated establishments (**51.8% to 57.4%**) than hurricanes (**20.7% to 27.3%**) or wildfires (**12.6% to 14.5%**).

![Inland floods place 51.8%–57.4% of rated establishments in higher-risk counties—more than double hurricane exposure (20.7%–27.3%) and four times wildfire (12.6%–14.5%).](/images/business-risk-hazard-exposure.png)

Crucially, **not every county receives a rating for every hazard**. Only **77.1%** of retail establishments sit in counties with an applicable hurricane rating. As a result, higher-risk hurricane counties hold **27.1% of *rated* retail establishments**—yet **20.9% of *all* matched retail establishments**. Treating unrated counties as zero risk quietly distorts budget comparisons.

![Los Angeles County leads the concentration tail with 28,998 retail, 25,110 hospitality, and 10,122 manufacturing establishments alongside a 100 composite score.](/images/business-risk-priority-counties.png)

## What this means for operations

County-level counts represent regional density, *not* where one specific company owns buildings. Dense metros like Los Angeles naturally sit at the top of both business count and hazard score. As a triage tool, FEMA's higher tiers plus a separate inland-flood screen quickly focus attention—while keeping unrated counties explicitly marked as "unknown" instead of "safe."

## Recommendation

**Use the two highest composite categories for an initial review, and evaluate inland flooding on its own track.**

1. **Map real site exposure.** Have operations overlay actual facilities, key suppliers, and transport corridors against the 179 higher-risk counties—and include a small sample below the cutoff so critical single-site bottlenecks are not missed.
2. **Keep denominators explicit.** Report both "% of *rated* sites" and "% of *all* sites" for each hazard so unrated areas are never mistaken for low-risk locations.
3. **Measure real readiness.** At the next continuity drill, compare site-level gaps found per review hour and recovery times against the existing plan before committing capital mitigation funds.

## Limitations and takeaway

County-level scores cannot estimate site-specific downtime, avoided losses, or return on mitigation spending. The two public sources also come from different release years (`2023` business patterns vs `2025` FEMA risk index).

**Key takeaway.** A broader risk threshold flags `80%` of sites and stalls triage. Focusing on the `179` higher-risk counties—with inland floods tracked separately and unrated counties kept explicit—creates an actionable starting map where just `10` counties hold a quarter of flagged business density.

## Technical notes

**Join and sector definitions.** Combined non-overlapping NAICS codes `44–45` (retail), `72` (accommodation & food services), and `31–33` (manufacturing). Excluded unknown county codes and checked one-to-one joins within each sector (`9,095` county–sector rows, all with composite scores).

**Verification.** For each hazard, higher-risk establishments divide by *applicable rated* establishments. The [reproduction check](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/scripts/recheck_sources.py) verifies both source hashes and compares regenerated sector summaries against published totals.
