# Project Plan: Antisocial Punishment and Cooperation

## Stage 01: Business and Societal Problem

- **Decision owner:** Policy Design Lead, Trust and Safety Lead, or Marketplace Governance Director.
- **Problem:** Groups often add peer penalties to stop free-riding. In many societies, peer penalties raise compliance yet destroy net group welfare.
- **Goal:** Identify why identical penalty rules succeed in some societies and collapse in others.
- **Dataset:** Herrmann, Thoni, and Gachter (2008), *Science*, CC0 archive on Zenodo (`4969858`).
- **Scope:** `65,880` dyadic rows, `21,960` player-periods, `1,120` participants, and `16` global cities.

## Stage 02: MECE Problem Structure

Four mutually exclusive branches explain cooperation and welfare loss:
1. **Payoff design:** Deadweight punishment costs (`1:3` ratio destroys `4` tokens per point sent).
2. **Horizon and delay:** Early enforcement cost versus late cooperation payback and end-game collapse.
3. **Behavioral response:** How free-riders and cooperators react after peers punish them in round `t`.
4. **Institutional context:** Rule of law, civic norms, and participant archetype mix across societies.

## Stage 03: Falsifiable Hypotheses

- **H1 (Welfare paradox):** Punishment raises contributions yet lowers 10-round net payoff in most cities. Fail if most cities gain welfare over 10 rounds.
- **H2 (Horizon delay):** More cities profit in rounds 6–10 than in rounds 1–5. Fail if early profitability equals or exceeds late profitability.
- **H3 (Asymmetric reaction):** Punishing cooperators drops next-round contribution relative to punished free-riders (`coop x punished < 0`). Fail if the interaction CI includes zero.
- **H4 (Retaliation and institutions):** Antisocial punishment strongly correlates with welfare loss across cities (`|r| > 0.7`), and blocking it suffices in all regimes. Fail if either claim breaks.

## Stages 04–09: Quality Gates

| Gate | Status | Evidence |
|---|---|---|
| G1 Business problem | Passed | Decision owner, governance choice, CC0 source |
| G2 Problem structure | Passed | MECE branches and falsifiable H1–H4 |
| G3 Data quality | Passed | SHA-256 pinned, `skiprows=3` clean `(65,880, 22)` |
| G4 Statistical validation | Passed | `2,000`-draw cluster bootstrap, CR1 OLS, `check.sql` (`21/21`) |
| G5 Insight quality | Passed | Static bound separated from causal behavior |
| G6 Storytelling and STE | In progress | 4 PNGs, STE-lint check, flagship post |
| G7 Recommendations | In progress | P1–P4 interventions, second-order risks, stop rules |
| G8 Export QA | Pending | Pytest, evidence check, build, Playwright |

## Evidence Boundary

This study analyzes controlled laboratory behavior among university students across 16 cities. It observes decisions rather than internal emotions. The asymmetric-ban counterfactual is a static accounting bound that holds contributions fixed.
