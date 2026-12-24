---
title: "Which hotel bookings put the most revenue at risk?"
date: 2026-12-25
capabilities:
  - data-science
  - data-analytics
  - business-intelligence
domains:
  - pricing-monetization
  - operations
tags: ["Python", "DuckDB", "Revenue management", "Temporal backtest"]
excerpt: "An audit of 117,398 hotel bookings separates PMS allotment artifacts from real flexible-channel risk and validates a leak-free booking-time scoring queue."
problem: "Across 117,398 valid commercial bookings (€42.71M booked), €16.72M (39.15%) was canceled. Which bookings should hotel revenue management target with confirmation or deposit friction without driving away low-risk direct guests?"
result: "Online TA drove 77.85% (€10.20M) of actionable No Deposit canceled revenue, while a leak-free booking-time model beat the policy table by +0.120 ROC-AUC (0.8166 vs 0.6965) and captured 62.54% of 2017 canceled revenue in the top 20% queue."
decision: "Do not add blanket deposits. Pilot a lightweight confirmation or refundable deposit prompt on the top 20% expected-loss No Deposit bookings in a randomized checkout test, recalibrating probabilities monthly."
featured: true
published: true
caseId: hotel-booking-cancellations
kind: flagship
codePath: tree/master/projects/hotel-booking-cancellations
displayOrder: -5
evidenceManifest: /data/evidence/hotel-booking-cancellations.json
evidenceVisuals:
  - /images/hotel-cancellations-exposure.png
  - /images/hotel-cancellations-seasonality-leadtime.png
  - /images/hotel-cancellations-backtest.png
header:
  teaser: /images/hotel-cancellations-exposure.png
---

## Separate PMS allotment artifacts from guest behavior first

Before modeling cancellation risk, I excluded **1,992** non-commercial or anomalous records from the **119,390** raw rows (`adr <= 0`: 1,960; `adr > 1,000`: 1 outlier at €5,400; `zero nights`: 715; `zero guests`: 180; categories overlap). The remaining **117,398** valid commercial bookings span **405,786** room nights and **€42.71M** in booked revenue, of which **€16.72M (`39.15%`)** was canceled (`37.49%` booking cancellation rate).

Auditing deposit types confirmed **H1**: **Non Refund** bookings (`14,587` raw rows, **99.36%** canceled) are not individual guests forfeiting deposits. They are **92.88%** exact-duplicate rows (`13,549`), **97.18%** Portuguese (`PRT`, `14,176`), and **97.20%** `Groups` or `Offline TA/TO` (`14,178`), canceled a median **102 days** before arrival (versus **35 days** for `No Deposit`). Removing exact duplicates collapses `Groups` cancellation from **61.73%** to **27.86%** and `Offline TA/TO` from **34.63%** to **14.91%**, while `Online TA` stays steady (`36.94%` → `35.57%`) and expands to **80.96%** of exact-deduplicated canceled revenue.

![Canceled booked revenue by top five market segments stacked by deposit type (left) and raw versus exact-deduplicated cancellation rates showing the Groups and Offline TA/TO collapse (right).](/images/hotel-cancellations-exposure.png)

## Actionable flexible risk concentrates in Online TA and peak/shoulder seasons

Restricting to actionable **No Deposit** bookings (`102,650` valid rows; **€39.04M** booked, **€13.10M** canceled, **€3.15M** late-canceled within 14 days of arrival) supports **H2**: **Online TA** accounts for **77.85%** (**€10.20M**) of flexible canceled revenue and **66.85%** (**€2.11M**) of late-cancel revenue.

By lead time, cancel rates climb monotonically from **9.2%** (`0–7d`) to **38.5%** (`181d+`), while dollar exposure peaks in `31–90d` (**€3.71M**) and `91–180d` (**€3.91M**). Late cancellations (`<= 14 days` before arrival)—the hardest nights to resell—concentrate in `8–30d` (**€1.19M**) and `31–90d` (**€0.76M**). Across the six `hotel × season` cells, **City Shoulder** (`Apr–Jun, Sep–Oct`: **€3.50M**, ADR €117) and **Resort Peak** (`Jul–Aug`: **€3.02M**, ADR €174) carry the heaviest seasonal revenue at risk.

![Actionable No Deposit canceled and late-cancel revenue by booking lead-time band (left) and canceled booked revenue by hotel and season with mean ADR (right).](/images/hotel-cancellations-seasonality-leadtime.png)

## A leak-free booking-time model beats the policy table and exposes drift

To mirror production scoring without look-ahead leakage, I trained strictly on resolved **2015–2016 `No Deposit` bookings** (`arrival_date < 2017-01-01` and `reservation_status_date < 2017-01-01`; `n = 66,194`, excluding `388` pre-2017 arrivals unresolved by year-end) and evaluated out-of-time on **2017 `No Deposit` arrivals** (`n = 36,068`, **€15.85M** booked, **€6.04M** canceled, **€1.02M** late-canceled).

The results support **H3** and **H4**:

| Model (2017 `No Deposit` test) | ROC-AUC | Avg Precision | Brier | Mean Pred vs Actual (`32.02%`) |
|---|---:|---:|---:|---:|
| Policy baseline (`hotel × segment × lead_band`) | 0.6965 | 0.4613 | 0.1960 | 30.90% (−1.12 pp) |
| Booking-time Logistic (scaled) | 0.7761 | 0.5506 | 0.1814 | 26.55% (−5.47 pp) |
| **Booking-time HGB** | **0.8166** | **0.6259** | **0.1631** | **27.05% (−4.97 pp)** |
| Leaky HGB (+ post-booking fields)* | 0.8617 | 0.7024 | 0.1486 | 26.11% (−5.91 pp) |

*\*Diagnostic only: adding `room_changed` (5.45% vs 41.85% cancel rate), `booking_changes` (16.04% vs 41.25%), parking spaces, and special requests creates an illusory +0.0451 AUC jump unavailable at booking time.*

Booking-time HGB beats the policy table by **+0.1201 ROC-AUC** (paired bootstrap 95% CI `+0.1152` to `+0.1256`). Ranked by expected canceled revenue (`p × booked_value`), the **Top 20%** HGB queue (`7,214` bookings) captures **62.54%** (**€3.78M**) of 2017 canceled revenue with **59.62%** targeting precision (**40.38%** false-positive rate) and **48.19%** of late-cancel revenue—beating the policy baseline (`57.99%`, `48.99%` precision, `38.30%` late) by **+4.54 pp** (95% CI `+3.84` to `+5.32 pp`) and booked-value-only sorting (`55.10%`, `41.99%` precision). Findings hold on both sensitivity checks: bookings *created and arriving in 2017* (`n = 24,837`, AUC `0.8131` vs `0.6968`, Top-20% `65.32%` vs `59.81%`) and *exact-deduplicated 2017 arrivals* (`n = 30,896`, AUC `0.8045` vs `0.7076`, Top-20% `62.24%` vs `58.28%`).

Because `No Deposit` cancellation rose from **27.09%** (`2015–2016`) to **32.02%** (`2017`), the uncalibrated 2015–2016 HGB probabilities underpredicted 2017 by **−4.97 pp** (**H4**)—confirming that probabilities must be recalibrated monthly before driving overbooking limits.

![Out-of-time 2017 ROC-AUC and average precision comparing strict booking-time models against the leaky diagnostic (left) and Top 10%/20%/30% canceled-revenue capture with precision (right).](/images/hotel-cancellations-backtest.png)

## Recommendation

**Reject blanket deposits and pilot a risk-targeted confirmation or refundable deposit prompt on the Top-20% expected-loss `No Deposit` bookings.**

1. **Controlled checkout A/B trial.** Randomly assign eligible Top-20% expected-loss `No Deposit` bookings (concentrated in `Online TA` during Resort Peak and City Shoulder) to control (current terms) versus a lightweight reconfirmation or refundable deposit prompt. Evaluate **net retained room revenue per checkout session**—capturing both cancellation reduction and any checkout abandonment.
2. **Sample size & guardrails.** At `alpha = 0.05` and `80%` power, detecting a **5.0 pp** cancellation drop from the `59.62%` Top-20% baseline requires **1,537** bookings per arm, while ruling out a **2.0 pp** checkout conversion drop (from an assumed `70%` baseline) requires **8,394** checkout sessions per arm. Roll back immediately if checkout conversion drops more than `2.0 pp`, guest walk/relocation rates breach target, or complaint rates spike.
3. **Monthly recalibration & PMS cleanup.** Recalibrate probabilities monthly on newly resolved bookings to correct temporal drift (**H4**), and separate group allotment blocks from individual reservations at PMS ingestion so `Non Refund` accounting codes stop distorting channel KPIs.

## Technical notes

**Source & attribution.** Portuguese hotel booking demand dataset (`hotels.csv`, `119,390` raw rows, arrivals `2015-07-01` to `2017-08-31`, CC BY 4.0) from [António, de Almeida & Nunes (2019), *Data in Brief*](https://doi.org/10.1016/j.dib.2018.11.126) via [TidyTuesday](https://github.com/rfordatascience/tidytuesday/blob/main/data/2020/2020-02-11/readme.md). Pinned SHA-256 verified unchanged: `7c2ae42a...1fc06`.

**Verification & evidence boundary.** Headline revenue, exclusion counts, the `Non Refund` duplicate audit, segment totals, lead-time bands, leakage checks, and temporal split counts were independently reproduced in DuckDB SQL (`check.sql` / `check.py`). Because PMS booking logs omit checkout abandoners and room costs, this study cannot estimate causal price elasticity or realized net revenue lift without a live checkout experiment.

[Problem-solving protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/hotel-booking-cancellations/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/hotel-booking-cancellations) · [All aggregate results](/data/hotel-cancellations-metrics.json)
