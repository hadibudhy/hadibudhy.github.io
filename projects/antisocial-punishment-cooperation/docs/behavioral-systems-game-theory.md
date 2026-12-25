# Behavioral Science, Systems Thinking, Game Theory & Decision Framework

## 1. Game-Theoretic Analysis

- **Stage game without punishment (`N`):**
  $$\pi_i = 20 - c_i + 0.4(c_i + \sum_{j \neq i} c_j) = 20 - 0.6 c_i + 0.4 \sum_{j \neq i} c_j$$
  Because the marginal private return is `-0.6 < 0`, **`c_i = 0` strictly dominates** every positive contribution (`Nash payoff = 20.0`). Yet mutual cooperation (`c_i = 20`) pays **`32.0`** — a classic **N-player Prisoner's Dilemma / collective action problem**.
- **Adding costly peer punishment (`P`, 1:3 ratio):**
  $$\pi_i^{\text{net}} = \pi_i - p_i^{\text{sent}} - 3 p_i^{\text{rec}}$$
  In standard self-interested backward induction, nobody pays `1` token to punish in Round 10 because future cooperation cannot be recovered. Empirically, **humans still punish heavily in Round 10** (`1.59` tokens/player in Civic cities, `2.55` in Retaliatory cities), revealing non-monetary motives (norm enforcement, fairness, or retaliation).
- **Welfare trade-off:** Every punishment token creates a **`4×` deadweight destruction** (`1` sender + `3` target). Prosocial punishment only pays off when it lifts contributions enough that `0.6 × Δ(pool)` exceeds `4 × punishment` — which happens by Round 6 in **9/16** Civic cities, and **never** in high-antisocial cities.

## 2. Behavioral Science & Psychological Mechanisms

*Boundary: We observe choices, not internal brain states. Interpretations below link observable patterns to established theory without diagnosing individuals.*

1. **Conditional Cooperation & Reciprocity:** In `N`, contributions decay steadily as cooperators mirror free-riding peers (`11.31 → 3.39` in Civic cities; `10.19 → 5.71` in Retaliatory cities).
2. **Asymmetric Sanction Response (Perceived Fairness / Norm Legitimacy):**
   - Free-riders hit by sanctions **increase** contributions (`+3.01` vs `+1.39` unpunished; CR1 OLS `got_pun = +1.47, t = 7.06`).
   - Cooperators hit by antisocial sanctions **withdraw faster** (`-1.52` vs `-0.81` unpunished; interaction `coop × punished = -1.73, t = -6.30`).
3. **Universal Retaliation (Direct Reciprocity / Negative Emotions):** Both punished free-riders (`2.27` vs `1.11`) and punished cooperators (`2.61` vs `1.09`) spike next-round punishment (`got_pun = +1.18, t = 6.30`). Notably, the `coop × punished` interaction for retaliation is **not** significant (`-0.42, t = -1.89, p = 0.059`) — **being sanctioned triggers counter-punishment regardless of whether the target broke a norm.**
4. **End-Game Effect (Present Bias / Horizon Collapse):** When the shadow of the future vanishes in Round 10, Civic contributions dip (`17.00 → 15.90`) and punishment more than doubles (`0.68 → 1.59`).

## 3. Systems Thinking & Feedback Loops

- **Balancing Civic Loop (`B1`):** Free-riding triggers targeted prosocial sanctions → low contributors raise cooperation (`+3.01`) → peer average rises → fewer future sanctions needed (`1.71 → 0.68` in Civic cities by Round 9).
- **Reinforcing Retaliation Spiral (`R1`):** Cooperators get hit by antisocial sanctions → retaliation spikes (`2.61`) and contributions drop (`-1.52`) → lower trust fuels more mutual punishment (`30,288` antisocial deadweight tokens, `49.4%` Retaliators in Retaliatory cities).
- **Critical Time Delay:** Even in Civic cities, punishment looks **net-negative in rounds 1–5** (`1/16` profitable). Short evaluation windows falsely terminate governance tools that pay off after Round 5.
- **High-Leverage Interventions (Meadows Hierarchy):** Changing the **rules of sanctioning** (who may punish whom) and **information visibility** (hiding punisher identity or routing enforcement through low-cost legitimate institutions) carries higher leverage than simply adding harsher fines.

## 4. Prioritized Strategic Recommendations & Second-Order Effects

| Priority | Problem / Opportunity | Intervention | Expected Behavioral Response | Second-Order Risk & Mitigation | Success KPI & Evaluation |
|---|---|---|---|---|---|
| **P1** | Unchecked peer sanctioning creates `R1` retaliation spirals (`39.4%` antisocial tokens) | **Replace open peer punishment with asymmetric, rule-gated escalation** (penalties apply only to verified below-threshold behavior via neutral audit, never mutual peer-to-peer fining) | Blocks antisocial targeting; keeps high cooperators engaged (`-1.52` drop prevented) | *Risk:* Gaming thresholds or perceived bureaucratic unfairness. *Mitigation:* Transparent criteria + appeal workflow | Antisocial/false-positive sanction rate `<5%`; net group welfare vs baseline |
| **P2** | Even zero antisocial punishment leaves `-4.84` loss in Retaliatory cities due to `5.52` prosocial cost | **Shift from costly punitive fines to positive incentives / recognition** (matching bonuses, priority access, visible cooperative defaults) | Avoids `4×` deadweight token destruction and universal retaliation spike (`+1.18`) | *Risk:* Crowding out intrinsic motivation when rewards end. *Mitigation:* Taper rewards gradually and retain social norms | Participation retention after taper; cost-per-cooperative-unit |
| **P3** | Short pilots misread Civic payback (`1/16` profitable in rounds 1–5 vs `9/16` in rounds 6–10) | **Run governance pilots long enough to clear the startup dip** (evaluate over ≥10 cycles / 2 quarters, track leading cooperation rate + lagging net welfare) | Separates temporary enforcement investment from chronic destructive conflict | *Risk:* Running a genuinely toxic policy too long. *Mitigation:* Hard stop rule if net welfare drops `>15%` AND cooperation fails to rise after 3 cycles | Net welfare crossover cycle; cooperation trend slope |
| **P4** | Retaliatory regimes differ structurally (`49.4%` vs `19.1%` Retaliators) | **Segment deployment by baseline trust / rule-of-law proxy** rather than rolling out one uniform policy | Avoids destroying `-9.55/round` in low-trust units while keeping gains in high-trust units | *Risk:* Stigmatizing low-trust teams. *Mitigation:* Frame as staged onboarding (positive incentives first, self-governance later) | Regime-stratified A/B pilot lift (cluster-randomized by team/site) |
