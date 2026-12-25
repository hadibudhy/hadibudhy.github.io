# Hotel Booking Cancellations & Revenue Exposure Protocol

This protocol uses the 10-stage structured problem-solving framework (`Define -> Decompose -> Hypothesize -> Prioritize -> Investigate -> Validate -> Decide -> Execute -> Evaluate -> Iterate`).

## Stage 01 · Define

**Decision owner.** Hotel revenue management for **City Hotel** and **Resort Hotel** (Portugal, arrivals `2015-07-01` to `2017-08-31`).

**Problem statement.** The raw file has `119,390` rows. Removing `1,992` non-commercial or anomalous rows (`adr <= 0`, `adr > 1,000`, `nights == 0`, or `guests == 0`) leaves `117,398` commercial bookings. Guests canceled **€16.72M (`39.15%`)** of **€42.71M** booked revenue. Revenue management must decide which bookings need a deposit or reconfirmation prompt. It must avoid treating PMS allotment artifacts as guest behavior or deterring low-risk direct guests.

**Scope and guardrails.**
- *In scope:* Commercial bookings (`adr > 0`, `adr <= 1,000`, `nights > 0`, `guests > 0`), deposit mix, segment loss, and seasonal loss. Also in scope: late cancellations (`<= 14 days`), booking-time scoring (`2015–2016` to `2017` `No Deposit`), and A/B test sizing.
- *Out of scope:* Causal price elasticity and demand curves (PMS logs omit checkout abandoners). Also out of scope: unmeasured room costs and individual guest profiling beyond booking fields.
- *Guardrails:* Checkout conversion drop (limit `2.0 pp`), false-positive friction on non-canceling guests, and overbooking walk rate.

## Stage 02 · MECE Issue Tree

1. **Commercial Scope, Anomalies and PMS Coding**
   - Non-commercial or anomalous rows (`adr <= 0`, `adr > 1,000`, `zero nights`, `zero guests`) and exact duplicates (`31,994` raw rows).
   - `Non Refund` deposit anomaly (`99.4%` canceled, mainly Portuguese `Groups` and `Offline TA/TO` allotments).
2. **Revenue and Late-Cancel Exposure by Segment and Deposit Type**
   - Split canceled booked revenue (`ADR × nights`) into `No Deposit` (actionable) versus `Non Refund` and `Refundable`.
   - Separate all cancellations from late cancellations (`<= 14` days before arrival).
3. **Lead-Time and Hotel × Season Risk**
   - Actionable `No Deposit` exposure across five lead bands (`0–7d`, `8–30d`, `31–90d`, `91–180d`, `181d+`).
   - Seasonal concentration across `City Hotel` and `Resort Hotel` (`Peak: Jul–Aug`, `Shoulder: Apr–Jun & Sep–Oct`, `Off-peak: Nov–Mar`).
4. **Out-of-Time Scoring, Leakage Audit and Calibration Drift**
   - Train on `No Deposit` bookings with `arrival_date < 2017-01-01` and `reservation_status_date < 2017-01-01`. Test on `2017` `No Deposit` arrivals.
   - Compare the policy table (`hotel × market_segment × lead_band`) with Logistic Regression and `HistGradientBoostingClassifier`.
   - Compare against a leaky diagnostic adding `assigned_room_type`, `booking_changes`, `required_car_parking_spaces`, and `total_of_special_requests`.
   - Measure 2017 calibration drift against the 2015–2016 training rate.

## Stage 03 · Registered Competing Hypotheses

- **H1 (`Non Refund` and Duplicate-Block Illusion).** `Non Refund` bookings (`99.4%` canceled) are mostly Portuguese `Groups` and `Offline TA/TO` duplicate blocks canceled early.
  - *Pass:* Exact duplicates exceed 90%, `PRT` exceeds 90%, and `Groups` plus `Offline TA/TO` exceed 90%. Removing `Non Refund` or duplicates leaves `Online TA` above 60% of canceled revenue.
  - *Fail:* `Non Refund` spans broad channels and countries with low duplication.
- **H2 (80/20 `Online TA` and Seasonal Concentration).** `Online TA` drives over 50% of `No Deposit` canceled and late-cancel (`<= 14d`) revenue. Resort Peak (`Jul–Aug`) and City Shoulder (`Apr–Jun, Sep–Oct`) rank top two.
  - *Pass:* Both `Online TA` shares exceed 50%, and those two seasonal cells rank top two.
- **H3 (Booking-Time Model Beats Policy Table Without Leakage).** On `2017` `No Deposit` arrivals, booking-time `HistGradientBoostingClassifier` beats the policy lookup by at least `+0.05` ROC-AUC. It excludes post-booking fields and improves Top-20% capture and precision.
  - *Pass:* Bootstrap 95% CI for `AUC(HGB) - AUC(Policy)` lies above `+0.05`. Top-20% HGB beats value-only and policy baselines, including on `booked >= 2017-01-01` and exact-dedup tests.
- **H4 (Temporal Calibration Drift).** The 2015–2016 model underpredicts the higher 2017 `No Deposit` cancel rate by at least `2.0 pp`. Teams must recalibrate each month before setting overbooking limits.
  - *Pass:* `|meanPredictedPct - actualCancelRatePct| >= 2.0 pp` for booking-time HGB on 2017 arrivals.

## Stage 04 · 80/20 Prioritization

1. Check the SHA-256 hash of `hotels.csv` and reconcile raw and commercial row counts first.
2. Separate `Non Refund` PMS artifacts and exact duplicates before training any model.
3. Focus actions on `No Deposit` `Online TA` and peak or shoulder bookings.
4. Exclude post-booking fields (`reservation_status`, `reservation_status_date`, `assigned_room_type`, `booking_changes`, `days_in_waiting_list`, `required_car_parking_spaces`, `total_of_special_requests`) from production scoring.

## Stages 07–10 · Decision, Pilot, Guardrails and PDCA Iteration

| Alternative | Action | Expected Upside | Key Risk | Verdict |
|---|---|---|---|---|
| **A. Status quo** | Keep `No Deposit` terms across flexible channels | Zero added checkout friction | Continues `€6.04M/yr` (2017 rate) in canceled bookings | Control only |
| **B. Blanket deposit** | Require prepayment on all `Online TA` and long-lead bookings | Broad nominal coverage | Hits low-risk guests (`40–60%` false positives in Top-30% value-only) | Reject |
| **C. Targeted prompt test** | Apply prompt only to **Top-20% expected-loss** `No Deposit` bookings | High revenue capture with fewer false positives | Drift or checkout drop if prompt is too strict | **Recommended** |

- **Execution / A/B Pilot (Stage 08):** Assign eligible Top-20% expected-loss `No Deposit` bookings randomly to control or a deposit prompt. Revenue Management owns thresholds. Data Science owns monthly recalibration. Distribution Ops tracks checkout prompts and walks.
- **Evaluation (Stage 09):**
  - *Primary metric:* Net retained room revenue per checkout session. It captures both cancellations and checkout abandonment.
  - *Sample size:* `analyze.py` computes two-proportion sizing (`alpha = 0.05`, `80%` power) for a `5.0 pp` cancel drop and `2.0 pp` conversion guardrail.
  - *Guardrails and stop rules:* Stop the test arm if checkout conversion drops over `2.0 pp`. Also stop if walk rates breach target or complaints spike.
- **Iterate (Stage 10 · PDCA):** Recalibrate probabilities each month on resolved bookings. Ask IT to separate group allotments from individual reservations at ingestion. Roll out only if net retained revenue beats control with guardrails intact.
