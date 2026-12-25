# Antisocial Punishment, Feedback Loops, and Cooperation

This project combines **pattern recognition, behavioral science, systems thinking, game theory, and applied psychology**. It uses the peer-reviewed Herrmann, Thoni, and Gachter (2008) dataset (`65,880` dyadic choices, `1,120` participants, `16` cities, CC0-1.0).

## Headline Findings

- **Welfare paradox:** Peer punishment raised contributions **`+50.8%`** (`8.79` to `13.25`), yet cut 10-round net payoff **`-16.6%`** (`25.27` to `21.09`). Thirteen of `16` cities lost net welfare.
- **Horizon delay:** Only **`1/16`** cities profited in rounds `1–5`. Nine of `16` flipped profitable in rounds `6–10`, then dropped to **`7/16`** in Round `10`.
- **Asymmetric behavior:** Punished free-riders raised contributions **`+3.01`**, while punished cooperators cut them **`-1.52`**. CR1 cluster OLS interaction was **`-1.73`** (`t = -6.30`, `p < 0.001`).
- **Universal retaliation:** Punished cooperators (`2.61` vs `1.09`) and punished free-riders (`2.27` vs `1.11`) both raised next-round punishment.
- **Institutional link:** Antisocial punishment correlated with welfare loss at **`r = -0.955`** across `16` cities (`30,288` deadweight tokens, **`39.4%`** of all punishment).
- **Counterfactual limit:** Removing antisocial punishment flipped Civic cities to **`+0.97`** gain per round. Retaliatory cities stayed negative at **`-4.84`** because prosocial enforcement still cost **`5.52`** tokens per round.

## Reproducible Setup

Install the existing analytics dependencies:

```powershell
python -m pip install -r analytics/requirements.txt
```

Run the pipeline, SQL verification, chart generator, and CI-safe tests from the repository root:

```powershell
# Download CC0 Zenodo dataset, run analysis, and write metrics JSON
python projects/antisocial-punishment-cooperation/analyze.py

# Independent DuckDB SQL check (21 exact checks)
python projects/antisocial-punishment-cooperation/check.py

# Generate 4 PNG visuals and schema-v2 evidence manifest
python projects/antisocial-punishment-cooperation/publish.py

# Run CI-safe mathematical and contract tests
python -m pytest analytics/tests/test_antisocial_punishment_cooperation.py -q
```

## Source Citation

Herrmann, B., Thoni, C., & Gachter, S. (2008). *Antisocial Punishment Across Societies*. Science, 319(5868), 1362–1367. `doi:10.1126/science.1153808`. Data archive: [Zenodo 4969858](https://zenodo.org/records/4969858) (CC0 mirror of Dryad `doi:10.5061/dryad.87301`).

## Documentation

- [Project Plan](PLAN.md)
- [Research Design and Data Dictionary](docs/research-design-and-data-dictionary.md)
- [Behavioral Science, Systems Thinking, and Game Theory](docs/behavioral-systems-game-theory.md)
