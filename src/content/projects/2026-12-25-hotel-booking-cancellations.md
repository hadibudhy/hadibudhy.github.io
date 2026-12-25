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
excerpt: "An audit of 117,398 hotel bookings isolates flexible-channel risk and tests a scoring queue."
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

## Why targeted deposits matter

Every empty hotel room on arrival night loses revenue forever. Yet strict deposits on every booking can deter reliable guests and lower conversion at checkout. Across **117,398** commercial bookings spanning **405,786** room nights, guests canceled **€16.72M (`39.15%`)** of **€42.71M** in booked revenue (**37.49%** of bookings).

This study answers three practical questions for revenue managers. First, do headline cancellation rates reflect real guest behavior or property-system coding? Second, where does actionable flexible-booking loss concentrate by channel, lead time, and season? Third, does a booking-time risk model outperform a simple policy table in future months?

## How I approached the problem

I removed **1,992** non-commercial or anomalous rows from **119,390** raw records (overlapping flags: `adr <= 0` in `1,960`, `adr > 1,000` in `1` outlier at €5,400, `zero nights` in `715`, and `zero guests` in `180`). I checked deposit codes and duplicate blocks before modeling.

For prediction, I trained only on resolved **2015–2016** flexible bookings (`n = 66,194`) and scored **2017** arrivals out-of-time (`n = 36,068`). **ROC-AUC** measures ranking skill (`0.5` equals chance, `1.0` equals perfect separation). **IQR** shows the middle half of prices (25th to 75th percentile).

## Non-refund deposit rates hide duplicate block artifacts

At first glance, **Non Refund** bookings look alarming. Across `14,587` raw rows, **99.36%** ended in cancellation. Closer inspection shows those rows do not reflect individual travelers forfeiting cash.

Of those `14,587` rows, **92.88%** (`13,549`) are exact duplicates, **97.18%** (`14,176`) come from Portugal (`PRT`), and **97.20%** (`14,178`) belong to `Groups` or `Offline TA/TO`. They cancel a median **102 days** before arrival, versus **35 days** for `No Deposit`. Removing exact duplicates drops `Groups` cancellation from **61.73%** to **27.86%** and `Offline TA/TO` from **34.63%** to **14.91%**. `Online TA` stays steady (**36.94%** to **35.57%**) and rises to **80.96%** of exact-deduplicated canceled revenue.

![Online TA drives €10.23M (61.2%) of canceled revenue, while Groups and Offline TA/TO collapse once duplicate allotment blocks come out (right).](/images/hotel-cancellations-exposure.png)

## Flexible risk concentrates in Online TA and peak seasons

After separating allotment artifacts, I focused on **102,650** actionable **No Deposit** bookings. Those bookings hold **€39.04M** booked, **€13.10M** canceled, and **€3.15M** late-canceled within 14 days of arrival. **Online TA** drives **77.85%** (**€10.20M**) of flexible canceled revenue and **66.85%** (**€2.11M**) of late-cancel revenue.

Cancellation rates climb with lead time, from **9.2%** (`0–7d`) to **38.5%** (`181d+`). Total canceled revenue peaks in `31–90d` (**€3.71M**) and `91–180d` (**€3.91M**). Late cancellations (`<= 14 days` before arrival) are the hardest nights to resell. They concentrate in `8–30d` (**€1.19M**) and `31–90d` (**€0.76M**).

Across all six `hotel × season` cells, **City Shoulder** (`Apr–Jun, Sep–Oct`, **€3.50M**) carries the largest loss. Its median ADR is **€112.67** (IQR `€93.68–€135.90`, mean `€117.44`). **Resort Peak** (`Jul–Aug`, **€3.02M**) ranks second. Its median ADR is **€170.00** (IQR `€131.00–€211.00`, mean `€173.59`). For `Online TA`, median ADR is **€110.00** (IQR `€85.50–€142.20`, mean `€117.99`).

![Mid-lead bookings carry the largest flexible dollar loss, while 8–30 day leads drive late cancellations (left). City Shoulder and Resort Peak dominate seasonal exposure (right).](/images/hotel-cancellations-seasonality-leadtime.png)

## A booking-time model beats the policy table in 2017

I next tested whether a risk score beats a simple rule book in **2017 `No Deposit` arrivals** (`n = 36,068`, **€15.85M** booked, **€6.04M** canceled, **€1.02M** late-canceled). The training rule excluded **388** pre-2017 arrivals still unresolved at year-end, blocking look-ahead leakage.

| Model (2017 `No Deposit` test) | ROC-AUC | Avg Precision | Brier | Mean Pred vs Actual (`32.02%`) |
|---|---:|---:|---:|---:|
| Policy baseline (`hotel × segment × lead_band`) | 0.6965 | 0.4613 | 0.1960 | 30.90% (−1.12 pp) |
| Booking-time Logistic (scaled) | 0.7761 | 0.5506 | 0.1814 | 26.55% (−5.47 pp) |
| **Booking-time HGB** | **0.8166** | **0.6259** | **0.1631** | **27.05% (−4.97 pp)** |
| Leaky HGB (+ post-booking fields)* | 0.8617 | 0.7024 | 0.1486 | 26.11% (−5.91 pp) |

*\*Diagnostic only. It adds `room_changed` (5.45% vs 41.85% cancel rate), `booking_changes` (16.04% vs 41.25%), parking spaces, and special requests. Those fields create an illusory +0.0451 AUC gain unavailable at booking time.*

Booking-time HGB beat the policy table by **+0.1201 ROC-AUC** (bootstrap 95% CI `+0.1152` to `+0.1256`). I ranked bookings by expected canceled revenue (`p × booked_value`). The **Top 20%** HGB queue (`7,214` bookings) captured **62.54%** (**€3.78M**) of 2017 canceled revenue. It reached **59.62%** precision (**40.38%** false-positive rate) and **48.19%** late-cancel capture.

That beat the policy table (**57.99%**, **48.99%** precision, **38.30%** late) by **+4.54 pp** (95% CI `+3.84` to `+5.32 pp`). It also beat booked-value sorting (**55.10%**, **41.99%** precision).

Both sensitivity checks support the same conclusion. Bookings created and arriving in 2017 (`n = 24,837`) gave AUC `0.8131` versus `0.6968` and Top-20% capture `65.32%` versus `59.81%`. Exact-deduplicated 2017 arrivals (`n = 30,896`) gave AUC `0.8045` versus `0.7076` and Top-20% capture `62.24%` versus `58.28%`.

![Booking-time HGB beat the policy table by +0.120 AUC without leakage (left). Its Top-20% queue captured 62.5% of 2017 canceled revenue at 60% precision (right).](/images/hotel-cancellations-backtest.png)

## What this means for the business

Blanket deposits penalize too many guests who plan to stay. Value-only sorting flags `58%` false positives in the Top 20%. Expected-loss scoring cuts that error share to `40%` while capturing more late-cancel dollars.

At the same time, the `No Deposit` cancel rate rose from **27.09%** (`2015–2016`) to **32.02%** (`2017`). Uncalibrated 2015–2016 HGB probabilities underpredicted 2017 by **−4.97 pp**. Teams must recalibrate probabilities each month before setting overbooking limits.

## Recommendation

**Reject blanket deposits. Test a reconfirmation or refundable deposit prompt on the Top-20% expected-loss `No Deposit` bookings.**

1. **Run a checkout A/B test.** Target eligible Top-20% expected-loss `No Deposit` bookings in `Online TA` during Resort Peak and City Shoulder. Assign bookings randomly to current terms or a lightweight deposit prompt. Measure **net retained room revenue per checkout session**.
2. **Meet sample-size targets.** Use `alpha = 0.05` and `80%` power. To detect a **5.0 pp** drop from `59.62%` canceled, collect **1,537** bookings per arm. To detect a **2.0 pp** checkout conversion drop from `70%`, collect **8,394** sessions per arm.
3. **Enforce rollback rules.** Stop the test arm if checkout conversion drops over `2.0 pp`. Also stop if walk rates breach target or complaints spike.
4. **Recalibrate and clean PMS data.** Recalibrate model probabilities each month on resolved bookings. Separate group allotment blocks from individual reservations at PMS ingestion.

## Limitations and takeaway

PMS booking logs omit checkout abandoners and room costs. This study cannot estimate causal price elasticity or net revenue lift without a live checkout test.

**Key takeaway.** Separating allotment artifacts from flexible bookings turns a messy `39%` loss figure into a clear target. Ranking by booking-time expected loss focuses friction on `20%` of bookings and captures `63%` of canceled revenue.

## Technical notes

**Hypothesis review.** **H1** (`Non Refund` duplicate-block artifact): supported (`92.88%` duplicates, `97.18%` `PRT`, `97.20%` `Groups`/`Offline TA/TO`). **H2** (`Online TA` and seasonal concentration): supported (`77.85%` of `No Deposit` canceled revenue). **H3** (booking-time HGB beats policy table without leakage): supported across main and sensitivity splits. **H4** (temporal drift `>= 2.0 pp`): supported (`−4.97 pp`).

**Source and attribution.** The dataset is `hotels.csv` from [António, de Almeida & Nunes (2019), *Data in Brief*](https://doi.org/10.1016/j.dib.2018.11.126) via [TidyTuesday](https://github.com/rfordatascience/tidytuesday/blob/main/data/2020/2020-02-11/readme.md) (CC BY 4.0). It has `119,390` raw rows covering arrivals from `2015-07-01` to `2017-08-31`. The SHA-256 hash matches `7c2ae42a...1fc06`.

**Verification.** DuckDB SQL (`check.sql` / `check.py`) independently reproduced headline revenue, exclusions, duplicates, segments, lead bands, leakage counts, and split counts.

[Problem-solving protocol](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/hotel-booking-cancellations/PLAN.md) · [Reproduction code](https://github.com/hadibudhy/hadibudhy.github.io/tree/master/projects/hotel-booking-cancellations) · [All aggregate results](/data/hotel-cancellations-metrics.json)
