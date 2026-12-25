# Bank Telemarketing Targeting Protocol

This protocol uses the 10-stage structured problem-solving framework (`Define -> Decompose -> Hypothesize -> Prioritize -> Investigate -> Validate -> Decide -> Execute -> Evaluate -> Iterate`).

## Stage 01 · Define

**Decision owner.** Retail bank outbound sales and CRM teams.

**Problem statement.** The campaign dataset covers `41,188` outbound calls from May 2008 to November 2010. Clients subscribed to a term deposit on `4,640` calls (`11.27%`). Sales teams have fixed monthly dial capacity. They must decide which prospects to call first. They also need to know if a machine learning model beats a simple 3-field rule across economic shifts.

**Scope and guardrails.**
- *In scope:* All `41,188` calls, chronological calendar reconstruction, macro regime shifts, and repeat-contact Simpson's paradox. Also in scope: random 5-fold CV versus 19-month walk-forward ranking, leakage tests, and holdout test sizing.
- *Out of scope:* Estimating agent call costs, deposit balances, or uncalled prospect behavior. The dataset omits those fields.
- *Guardrails:* Opt-out or complaint rate (limit `+1.0 pp`), wasted agent dial time, and monthly calibration error.

## Stage 02 · MECE Issue Tree

1. **Data Integrity, Calendar Reconstruction and Sentinels**
   - Check `12` exact duplicate rows, `pdays = 999` sentinel (`39,673` rows), and `duration = 0` (`4` rows).
   - Reconstruct chronological `year` and `ym` across all `26` active months (`2008-05` to `2010-11`).
2. **Macroeconomic Regime and List-Composition Shift**
   - Track calls, conversion rate, `euribor3m`, `nr.employed`, and prior-success share across `2008`, `2009`, and `2010`.
3. **Repeat-Contact Simpson's Paradox**
   - Compare conversion across `campaign` call bands (`1`, `2`, `3`, `4–5`, `6+`) pooled and within each year.
4. **Random CV Versus Expanding Walk-Forward Ranking**
   - Compare 5-fold random CV against 19-month expanding walk-forward evaluation (`2009–2010`).
   - Compare a smoothed 3-field rule (`poutcome × age_band × contact`) against five machine learning variants.
   - Audit post-call `duration` leakage, outcome-censored `campaign`, macro extrapolation failure, and calibration drift.

## Stage 03 · Registered Competing Hypotheses

- **H1 (Macro Shift Drives Random-CV Illusion).** Random 5-fold CV overstates pre-call macro HGB ROC-AUC by at least `+0.10`.
  - *Pass:* `AUC(random 5-fold) - PoolAUC(walk-forward) >= 0.10` for the macro HGB model.
  - *Fail:* Walk-forward macro AUC stays within `0.10` of random 5-fold CV.
- **H2 (Repeat-Contact Drop Is Partially Simpson's Paradox).** The pooled drop from `1` call to `6+` calls narrows below `1.0 pp` inside `2008`. It stays above `10.0 pp` in `2009` and `2010`.
  - *Pass:* `drop_2008 < 1.0 pp`, `drop_2009 > 10.0 pp`, and `drop_2010 > 10.0 pp`.
- **H3 (Simple 3-Field Rule Beats ML in Walk-Forward Ranking).** Across `19` future months (`2009–2010`), a smoothed 3-field rule matches or beats pre-dial and macro HGB models.
  - *Pass:* The 3-field rule achieves equal or higher within-month AUC and Monthly Top-20% capture than both Pre-dial HGB and Macro+Client HGB.
- **H4 (Out-of-Time Calibration Drift).** Expanding pre-dial models mispredict future conversion rates by at least `5.0 pp`.
  - *Pass:* `|meanPredictedPct - actualCancelRatePct| >= 5.0 pp` on `2009–2010` walk-forward calls.

## Stage 04 · 80/20 Prioritization

1. Check the SHA-256 hash of `bank_marketing.zip` and reconstruct chronology first.
2. Remove post-call `duration` and outcome-censored `campaign` from production features.
3. Test macro extrapolation in expanding walk-forward splits before building complex ML pipelines.

## Stages 07–10 · Decision, Pilot, Guardrails and PDCA Iteration

| Alternative | Action | Expected Upside | Key Risk | Verdict |
|---|---|---|---|---|
| **A. Mass dialing** | Dial lists uniformly with no attempt cap | Zero scoring setup | Low conversion and high agent fatigue | Control only |
| **B. Macro+Client ML** | Deploy HGB with macro indicators | Strong random-CV score | Collapses across regime shifts | Reject |
| **C. 3-field rule + cap** | Rank by `poutcome × age × contact` and cap at `3` calls | Higher capture with zero black-box drift | Raw rates drift under macro shifts | **Recommended** |

- **Execution / Holdout Pilot (Stage 08):** Assign eligible prospects randomly to control or the 3-field rule with a `3`-call cap. CRM owns the contact list and cap. Data Science checks monthly drift. Sales Ops tracks agent hours and opt-outs.
- **Evaluation (Stage 09):**
  - *Primary metric:* Subscriptions per `1,000` dialed calls and net deposit margin per agent hour.
  - *Sample size:* `analyze.py` computes two-proportion sizing (`alpha = 0.05`, `80%` power) for a `+3.0 pp` lift and `+1.0 pp` opt-out guardrail.
  - *Guardrails and stop rules:* Stop the test arm if opt-outs rise over `1.0 pp`. Also stop if agent talk time per subscription rises above control.
- **Iterate (Stage 10 · PDCA):** Refit the 3-field lookup table each month on resolved calls. Replace raw probabilities with rank deciles for budget forecasts. Keep ML out of production until it beats the rule across three consecutive quarters.
