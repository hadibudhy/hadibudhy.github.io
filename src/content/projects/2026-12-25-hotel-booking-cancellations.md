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
excerpt: "An audit of 117,398 hotel bookings separates PMS allotment artifacts from flexible-channel risk. It tests a leak-free scoring queue."
problem: "Guests canceled €16.72M (39.15%) of €42.71M across 117,398 commercial bookings. Which bookings warrant a deposit prompt without deterring low-risk direct guests?"
result: "Online TA drove 77.85% (€10.20M) of No Deposit canceled revenue. A booking-time model beat the policy table by +0.120 ROC-AUC (0.8166 vs 0.6965). Its top 20% queue captured 62.54% of 2017 canceled revenue."
decision: "Do not add blanket deposits. Test a reconfirmation or refundable deposit prompt on the top 20% expected-loss No Deposit bookings. Recalibrate model probabilities each month."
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

Before modeling cancellation risk, I removed **1,992** non-commercial or anomalous records from the **119,390** raw rows. The exclusions overlap: `adr <= 0` (`1,960`), `adr > 1,000` (`1` outlier at €5,400), `zero nights` (`715`), and `zero guests` (`180`). The remaining **117,398** commercial bookings cover **405,786** room nights and **€42.71M** in booked revenue. Guests canceled **€16.72M (`39.15%`)**, or **37.49%** of those bookings.

The deposit audit supports **H1**. **Non Refund** bookings (`14,587` raw rows, **99.36%** canceled) do not reflect guests forfeiting deposits. Of those rows, **92.88%** (`13,549`) are exact duplicates, **97.18%** (`14,176`) come from Portugal (`PRT`), and **97.20%** (`14,178`) belong to `Groups` or `Offline TA/TO`. They cancel a median **102 days** before arrival, versus **35 days** for `No Deposit`. Removing exact duplicates drops `Groups` cancellation from **61.73%** to **27.86%** and `Offline TA/TO` from **34.63%** to **14.91%**. `Online TA` stays stable (**36.94%** to **35.57%**) and reaches **80.96%** of exact-deduplicated canceled revenue.

![Canceled booked revenue for the top five market segments by deposit type (left). Raw and exact-deduplicated cancellation rates (right).](/images/hotel-cancellations-exposure.png)

## Actionable flexible risk concentrates in Online TA and peak or shoulder seasons

I restricted the exposure analysis to **102,650** actionable **No Deposit** bookings. Those bookings hold **€39.04M** booked, **€13.10M** canceled, and **€3.15M** late-canceled within 14 days of arrival. Supporting **H2**, **Online TA** accounts for **77.85%** (**€10.20M**) of flexible canceled revenue and **66.85%** (**€2.11M**) of late-cancel revenue.

Cancellation rates rise monotonically with lead time, from **9.2%** (`0–7d`) to **38.5%** (`181d+`). Total canceled revenue peaks in `31–90d` (**€3.71M**) and `91–180d` (**€3.91M**). Late cancellations (`<= 14 days` before arrival) are the hardest nights to resell. They concentrate in `8–30d` (**€1.19M**) and `31–90d` (**€0.76M**). Across all six `hotel × season` cells, **City Shoulder** (`Apr–Jun, Sep–Oct`, **€3.50M**, ADR €117) carries the largest loss. **Resort Peak** (`Jul–Aug`, **€3.02M**, ADR €174) ranks second.

![No Deposit canceled and late-cancel revenue by lead-time band (left). Canceled booked revenue by hotel and season with mean ADR (right).](/images/hotel-cancellations-seasonality-leadtime.png)

## A leak-free booking-time model beats the policy table and exposes drift

To prevent look-ahead leakage, I trained only on resolved **2015–2016 `No Deposit` bookings** (`n = 66,194`). Both `arrival_date` and `reservation_status_date` fell before `2017-01-01`. This rule excluded **388** pre-2017 arrivals still unresolved at year-end. I scored **2017 `No Deposit` arrivals** out-of-time (`n = 36,068`). Those arrivals hold **€15.85M** booked, **€6.04M** canceled, and **€1.02M** late-canceled.

The results support **H3** and **H4**:

| Model (2017 `No Deposit` test) | ROC-AUC | Avg Precision | Brier | Mean Pred vs Actual (`32.02%`) |
|---|---:|---:|---:|---:|
| Policy baseline (`hotel × segment × lead_band`) | 0.6965 | 0.4613 | 0.1960 | 30.90% (−1.12 pp) |
| Booking-time Logistic (scaled) | 0.7761 | 0.5506 | 0.1814 | 26.55% (−5.47 pp) |
| **Booking-time HGB** | **0.8166** | **0.6259** | **0.1631** | **27.05% (−4.97 pp)** |
| Leaky HGB (+ post-booking fields)* | 0.8617 | 0.7024 | 0.1486 | 26.11% (−5.91 pp) |

*\*Diagnostic only. It adds `room_changed` (5.45% vs 41.85% cancel rate), `booking_changes` (16.04% vs 41.25%), parking spaces, and special requests. Those fields create an illusory +0.0451 AUC gain unavailable at booking time.*

Booking-time HGB beats the policy table by **+0.1201 ROC-AUC** (bootstrap 95% CI `+0.1152` to `+0.1256`). I ranked bookings by expected canceled revenue (`p × booked_value`). The **Top 20%** HGB queue (`7,214` bookings) captures **62.54%** (**€3.78M**) of 2017 canceled revenue. It achieves **59.62%** precision (**40.38%** false-positive rate) and **48.19%** late-cancel capture. That beats the policy table (**57.99%**, **48.99%** precision, **38.30%** late) by **+4.54 pp** (95% CI `+3.84` to `+5.32 pp`). It also beats booked-value sorting (**55.10%**, **41.99%** precision).

Both sensitivity tests support **H3**. Bookings created and arriving in 2017 (`n = 24,837`) give AUC `0.8131` versus `0.6968` and Top-20% capture `65.32%` versus `59.81%`. Exact-deduplicated 2017 arrivals (`n = 30,896`) give AUC `0.8045` versus `0.7076` and Top-20% capture `62.24%` versus `58.28%`.

The `No Deposit` cancel rate rose from **27.09%** (`2015–2016`) to **32.02%** (`2017`). Uncalibrated 2015–2016 HGB probabilities underpredicted 2017 by **−4.97 pp** (**H4**). Teams must recalibrate probabilities each month before setting overbooking limits.

![Out-of-time 2017 ROC-AUC and average precision for booking-time and leaky models (left). Top 10%/20%/30% revenue capture and precision (right).](/images/hotel-cancellations-backtest.png)

## Recommendation

**Reject blanket deposits. Test a reconfirmation or refundable deposit prompt on the Top-20% expected-loss `No Deposit` bookings.**

1. **Run a checkout A/B test.** Target eligible Top-20% expected-loss `No Deposit` bookings in `Online TA` during Resort Peak and City Shoulder. Assign bookings randomly to current terms or a lightweight deposit prompt. Measure **net retained room revenue per checkout session**.
2. **Meet sample-size targets.** Use `alpha = 0.05` and `80%` power. To detect a **5.0 pp** drop from `59.62%` canceled, collect **1,537** bookings per arm. To detect a **2.0 pp** checkout conversion drop from `70%`, collect **8,394** sessions per arm.
3. **Enforce rollback rules.** Stop the test arm if checkout conversion drops over `2.0 pp`. Also stop if walk rates breach target or complaints spike.
4. **Recalibrate and clean PMS data.** Recalibrate model probabilities each month on resolved bookings (**H4**). Separate group allotment blocks from individual reservations at PMS ingestion.

## Technical notes

**Source and attribution.** The dataset is `hotels.csv` from [António, de Almeida & Nunes (2019), *Data in Brief*](https://doi.org/10.1016/j.dib.2018.11.126) via [TidyTuesday](https://github.com/rfordatascience/tidytuesday/blob/main/data/2020/2020-02-11/readme.md) (CC BY 4.0). It has `119,390` raw rows covering arrivals from `2015-07-01` to `2017-08-31`. The SHA-256 hash matches `7c2ae42a...1fc06`.

**Checks and evidence boundary.** DuckDB SQL (`check.sql` / `check.py`) independently reproduced headline revenue, exclusions, duplicates, segments, lead bands, leakage counts, and split counts. PMS booking logs omit checkout abandoners and room costs. Thus, this study cannot estimate causal price elasticity or net revenue lift without a live checkout test.

[Problem-solving protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/hotel-booking-cancellations/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/hotel-booking-cancellations) · [All aggregate results](/data/hotel-cancellations-metrics.json)
