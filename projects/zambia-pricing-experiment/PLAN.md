# Zambia Handwashing Facility Randomized Pricing Protocol

**Decision.** A social-enterprise or consumer-goods pricing team is evaluating whether to subsidize or discount a durable household product (250 ZMW list price) and wants to know what a small 160-household randomized pricing experiment can support—and whether to run a full-scale commercial pricing trial.

## MECE Issue Tree

1. **Experimental Validity & Design Boundary (`zambia-phase2.csv`, primary experiment)**
   - Key uniqueness (`160` unique `hhid`s), non-equal randomized arm sizes (`40`, `39`, `41`, `40`), missingness (`11` `stated_wtp`, `1` `employment`, `1` `floor`, `2` `roof`), and covariate balance across arms (`community`, `hwise_cat`, `wealth`).
   - Meaning of the `50 ZMW` study gift: `effective_price = 250 * (1 - discount) - 50`, turning `80% off` into `0 ZMW` net out-of-pocket (foregone gift only).
   - Contrast with `zambia-phase1.csv` (`60` households, 3-product choice set, `25%/50%/75%` discounts, different gift/choice structure).
2. **Causal Treatment Effect of Assigned Discounts (Primary Outcome)**
   - Discrete purchase uptake across the 4 assigned discount offers (`20%`, `40%`, `60%`, `80%`) with Wilson 95% intervals, Newcombe-Wilson risk differences, and Cochran-Armitage trend test.
   - Robustness to baseline `wealth` imbalance and community stratification (`George` vs `Matero`).
3. **Stated Willingness to Pay vs Observed Behavior**
   - Missingness pattern (`11/101` buyers missing `stated_wtp` vs `0/59` non-buyers—MNAR selection).
   - Boundary/hypothetical inconsistency (`23` non-buyers stating `stated_wtp == effective_price` and `4` stating `stated_wtp > effective_price`), and sensitivity bounds comparing naive stated-WTP curves against observed uptake.
4. **Community Subgroup Heterogeneity & Phase 1 Context**
   - Exploratory comparison across `George` (`n=80`) and `Matero` (`n=80`) plus formal interaction check (noting low power at `n ~ 20` per cell).
   - Separate contextual comparison with `zambia-phase1.csv` (`n=60`).

## Priorities Before Comparison

1. Verify SHA-256 checksums of `zambia-phase1.csv` and `zambia-phase2.csv` against `analysis_data/portfolio-sources/sources.json` without modifying source files.
2. Preserve observed unequal arm denominators (`40, 39, 41, 40`) in all rate, difference, and confidence-interval calculations.
3. Do not fit or extrapolate a smooth continuous retail demand curve across only four discrete, gift-subsidized offers.
4. Keep `stated_wtp` separate from observed purchases and never present this study as a retail price recommendation.

## Registered Competing Hypotheses

- **H1 (Monotonic Randomized Uptake).** Purchase uptake increases monotonically across the four assigned discount arms (`20%` -> `40%` -> `60%` -> `80%`), with a statistically significant positive trend.
  - *Supported* if observed uptake rises at every step and the two-sided Cochran-Armitage trend test has `p < 0.01`, with `80%` vs `20%` Newcombe-Wilson 95% CI strictly positive. *Rejected* if non-monotonic or `p >= 0.05`.
- **H2 (Stated WTP Overstates Realized Uptake).** Naive demand constructed from `stated_wtp >= price` (dropping missing values) overstates realized purchase uptake at intermediate offers (`50`, `100`, `150` ZMW) due to missing-not-at-random buyer omissions and hypothetical/boundary `No` responses.
  - *Supported* if naive stated-WTP uptake exceeds observed uptake at all three positive effective prices (`50`, `100`, `150` ZMW) or if missingness is concentrated exclusively in one outcome group (`p < 0.01` Fisher test).
- **H3 (Community Heterogeneity).** The discount-to-uptake slope differs meaningfully between `George` and `Matero`.
  - *Supported* only if a logistic `outcome ~ discount_pct * community` interaction test reaches `p < 0.05` (with `80` households per community); otherwise labeled *inconclusive / exploratory* due to small cell sizes (`19–21` per arm-community cell).
- **H4 (Phase 1 vs Phase 2 Transferability).** Phase 1 (`n=60`, 3-product choice, `25%/50%/75%`) exhibits a similar discount gradient (`18.2% -> 68.2% -> 85.2%`), yet cannot be pooled directly with Phase 2 due to product choice and gift differences.
  - *Supported* as directional context if Phase 1 trend `p < 0.01` while design fields (`hwf_combo`, `discount` levels) confirm non-comparability with Phase 2.

## Operational Pricing Trial & Evaluation Design

- **Decision:** Proceed to a **multi-arm operational field pricing trial** before setting any retail price or subsidy budget.
- **Primary outcome:** Completed, paid, uncancelled household installations within `14` days of offer.
- **Minimum useful effect (MUE):** `>= +10 pp` net uptake gain per `50 ZMW` subsidy step, or positive contribution margin net of subsidy and fulfillment cost.
- **Sample-size method:** Two-proportion power calculation (`80%` power, `alpha = 0.05` two-sided) targeting `10 pp` differences around `45%–55%` baseline requires ~`390` households per arm (`1,560+` total across 4 arms), far larger than the `n=40` pilot arms.
- **Stopping rule & guardrails:** Pre-registered interim check at 50% enrollment with O'Brien-Fleming bounds; halt any arm where unit contribution minus subsidy breaches budget floor or 30-day cancellation/non-payment exceeds `10%`.
