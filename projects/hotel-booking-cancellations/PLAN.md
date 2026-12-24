# Hotel Booking Cancellations & Revenue Exposure Protocol

Structured around the 10-stage hypothesis-driven, evidence-based problem-solving framework (`Define -> Decompose -> Hypothesize -> Prioritize -> Investigate -> Validate -> Decide -> Execute -> Evaluate -> Iterate`).

## Stage 01 · Define

**Decision owner.** Hotel revenue management overseeing **City Hotel** and **Resort Hotel** (Portugal, arrivals `2015-07-01` to `2017-08-31`).

**Problem statement.** Across `117,398` valid commercial bookings (`119,390` raw rows less `1,992` non-commercial or anomalous records with `adr <= 0`, `adr > 1,000`, `nights == 0`, or `guests == 0`), **€16.72M of €42.71M booked revenue (`39.15%`) was canceled**. Revenue management must decide *which* bookings warrant confirmation or deposit friction before arrival—without treating PMS allotment artifacts as guest behavior or deploying blanket policies that drive away low-risk direct guests.

**Scope & guardrails.**
- *In scope:* Valid commercial bookings (`adr > 0`, `adr <= 1,000`, `nights > 0`, `guests > 0`), deposit policy mix, segment and seasonal revenue exposure, late cancellations (`<= 14 days` before arrival), strict booking-time cancellation scoring (`2015–2016` resolved → `2017` `No Deposit` arrivals), and checkout A/B pilot sizing.
- *Out of scope:* Estimating causal price elasticity or demand curves (checkout abandoners are absent from PMS booking logs), unverified room-cost/overbooking-walk accounting, and individual guest profiling beyond booking attributes.
- *Guardrails:* Checkout conversion rate (do not trigger >`2.0 pp` abandonment), false-positive friction rate on non-canceling guests, and overbooking relocation/walk rate.

## Stage 02 · MECE Issue Tree

1. **Commercial Scope, Anomalies & PMS Coding**
   - Non-commercial / anomalous records (`adr <= 0`, `adr > 1,000`, `zero nights`, `zero guests`) and exact-duplicate row clusters (`31,994` raw rows).
   - `Non Refund` deposit anomaly (`99.4%` cancellation rate concentrated in Portuguese `Groups` / `Offline TA/TO` allotments canceled far ahead of arrival).
2. **Revenue & Late-Cancel Exposure by Segment & Deposit Type**
   - Decompose canceled booked revenue (`ADR × nights`) into `No Deposit` (actionable) vs `Non Refund` / `Refundable`.
   - Separate all cancellations from late cancellations (`<= 14` days prior to arrival), where rooms are hardest to resell.
3. **Lead-Time & Hotel × Season Perishable-Capacity Risk**
   - Actionable `No Deposit` exposure across five lead-time bands (`0–7d`, `8–30d`, `31–90d`, `91–180d`, `181d+`).
   - Seasonal concentration across `City Hotel` and `Resort Hotel` (`Peak: Jul–Aug`, `Shoulder: Apr–Jun & Sep–Oct`, `Off-peak: Nov–Mar`).
4. **Out-of-Time Scoring, Leakage Audit & Calibration Drift**
   - Strict temporal split: train on `No Deposit` bookings with `arrival_date < 2017-01-01` AND `reservation_status_date < 2017-01-01`; evaluate on `2017` `No Deposit` arrivals.
   - Compare policy lookup (`hotel × market_segment × lead_band`) against booking-time Logistic Regression and `HistGradientBoostingClassifier`.
   - Contrast with a leaky diagnostic adding post-booking PMS fields (`assigned_room_type`, `booking_changes`, `required_car_parking_spaces`, `total_of_special_requests`).
   - Measure 2017 calibration drift relative to 2015–2016 training prevalence.

## Stage 03 · Registered Competing Hypotheses

- **H1 (`Non Refund` & Duplicate-Block Illusion).** `Non Refund` bookings (`99.4%` cancel rate) are predominantly Portuguese `Groups` / `Offline TA/TO` exact-duplicate allotment blocks canceled well before arrival rather than individual guests forfeiting deposits.
  - *Pass:* >90% of `Non Refund` rows are exact duplicates, >90% are `PRT`, >90% are `Groups` or `Offline TA/TO`, and removing `Non Refund` or exact duplicates leaves `Online TA` at >60% of canceled booked revenue. *Fail:* `Non Refund` spans broad channels/countries with low duplication.
- **H2 (80/20 `Online TA` & Seasonal Concentration).** Actionable `No Deposit` canceled revenue and late-cancel (`<= 14d`) revenue concentrate in `Online TA` (>50% share), with Resort Peak (`Jul–Aug`) and City Shoulder (`Apr–Jun, Sep–Oct`) carrying the heaviest seasonal revenue at risk.
  - *Pass:* `Online TA` exceeds 50% of `No Deposit` canceled revenue and late-cancel revenue, and Resort Peak + City Shoulder rank top two across the six `hotel × season` cells.
- **H3 (Strict Booking-Time Model Beats Policy Table Without Leakage).** On `2017` `No Deposit` arrivals, a strict booking-time `HistGradientBoostingClassifier` beats the smoothed `hotel × market_segment × lead_band` policy lookup by `>= +0.05` ROC-AUC and captures more canceled revenue with higher targeting precision at Top 20%, while excluding post-booking fields.
  - *Pass:* Paired bootstrap 95% CI for `AUC(HGB) - AUC(Policy)` lies strictly above `+0.05`, Top-20% HGB captures more canceled revenue and higher cancel rate than both value-only and policy baseline, and results hold on `booked >= 2017-01-01` and exact-dedup sensitivities.
- **H4 (Temporal Calibration Drift).** Because `No Deposit` cancellation rates rose in `2017` vs `2015–2016`, uncalibrated 2015–2016 model probabilities systematically underpredict 2017 cancellation rates (`|mean_p - actual| >= 2.0 pp`), requiring monthly recalibration before driving overbooking limits.
  - *Pass:* `|meanPredictedPct - actualCancelRatePct| >= 2.0 pp` for booking-time HGB on 2017 arrivals.

## Stage 04 · 80/20 Prioritization

1. Verify SHA-256 digest of `hotels.csv` and reconcile raw/valid commercial row counts before computing any KPI.
2. Isolate the `Non Refund` PMS artifact and exact-duplicate clusters before fitting any model—otherwise models learn allotment accounting instead of guest risk.
3. Focus operational interventions on `No Deposit` `Online TA` and high-value peak/shoulder bookings where perishable room nights are concentrated.
4. Exclude post-booking fields (`reservation_status`, `reservation_status_date`, `assigned_room_type`, `booking_changes`, `days_in_waiting_list`, `required_car_parking_spaces`, `total_of_special_requests`) from production scoring.

## Stages 07–10 · Decision, Pilot, Guardrails & PDCA Iteration

| Alternative | Action | Expected Upside | Key Risk | Verdict |
|---|---|---|---|---|
| **A. Status quo** | Keep uniform `No Deposit` terms across flexible channels | Zero added checkout friction | Continues absorbing `€6.04M/yr` (2017 run rate) in flexible canceled bookings | Baseline control only |
| **B. Blanket deposit rule** | Require prepayment/deposit on all `Online TA` & long-lead bookings | Broadest nominal risk coverage | Hits low-risk guests (`40–60%` false positives in Top-30% value-only), risking severe checkout abandonment | Reject |
| **C. Risk-targeted confirmation / deposit pilot** | Apply reconfirmation or refundable deposit prompt only to **Top-20% expected-loss** (`p_hgb × booked_value`) `No Deposit` bookings | Captures majority of canceled and late-cancel value with higher precision than value-only or policy rules | Calibration drift or OTA conversion drop if prompt is too aggressive | **Recommended pilot** |

- **Execution / A/B Pilot (Stage 08):** Randomized checkout trial assigning eligible Top-20% expected-loss `No Deposit` bookings (primarily `Online TA` peak/shoulder) to control (current terms) vs lightweight reconfirmation/deposit prompt. Assign owners: Revenue Management (policy & thresholds), Data Science (monthly recalibration & scoring), Distribution/OTA Ops (checkout prompt & walk tracking).
- **Evaluation (Stage 09):**
  - *Primary metric:* Net retained room revenue per eligible checkout session (accounts for both cancellation reduction *and* checkout abandonment).
  - *Sample size:* Two-proportion power sizing (`alpha = 0.05`, `80%` power) calculated dynamically in `analyze.py` for detecting a `5.0 pp` cancellation reduction or `2.0 pp` checkout conversion guardrail.
  - *Guardrails & rollback:* Halt the test arm immediately if checkout conversion drops `> 2.0 pp`, walk/relocation rate exceeds target, or guest complaint rate spikes above baseline.
- **Iterate (Stage 10 · PDCA):** Recalibrate model probabilities monthly using newly resolved bookings; re-run duplicate/PMS audits with IT to separate group allotments from individual reservations at ingestion; graduate to staged rollout only if net retained revenue per checkout session beats control with guardrails intact.
