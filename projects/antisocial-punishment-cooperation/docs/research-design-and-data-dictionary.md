# Research Design, Dataset Evaluation, and Data Dictionary

## 1. Candidate Dataset Evaluation Matrix

| Candidate | Source & URL | License | Observations & Vars | Time / Geo Scope | Strengths & Limitations | Decision |
|---|---|---|---|---|---|---|
| **A. Antisocial Punishment Across Societies (Herrmann, Thöni & Gächter, 2008)** | Zenodo `4969858` (mirror of Dryad `doi:10.5061/dryad.87301`) | CC0-1.0 | `65,880` dyadic rows (`21,960` player-periods), `22` vars, `1,120` subjects | 2000s lab sessions, `16` global cities | Controlled `N` vs `P` counterfactual, explicit payoffs, cross-societal institutions (`ruleoflaw`, `civic`). Lab student sample; fixed 10-round horizon. | **Selected** |
| **B. Group Size Effects in Public Goods Games** | Zenodo `2565197` (`2018A1ECOCOOPANSA01ONL1000ESPMAD.csv`) | CC-BY-4.0 | ~`25 KB`, single city | Spain only | Clean PGG design, but too small and lacks cross-societal institutional variance. | Rejected |
| **C. NYC DOHMH Restaurant Inspections** | NYC Open Data (`nyc_restaurants.csv`, local) | Public | `144.9 MB` | NYC only | High volume, but observational grades lack controlled counterfactuals or explicit game-theoretic payoffs. | Rejected |

## 2. Experimental Protocol (Within-Subject Design)

- Each group has **4 anonymous participants** (`n = 4`) playing **10 repeated rounds** (`period = 1..10`) under fixed partner matching.
- Each round starts with an endowment of **20 tokens**. Players contribute `c_i ∈ [0, 20]` to a shared pool. Each token in the pool returns `0.4` tokens to every group member (`MPCR = 0.4`, social multiplier `1.6`).
- In the **P-experiment**, players observe each peer's contribution and assign `0–10` punishment points. Each point costs the punisher **1 token** and deducts **3 tokens** from the target (`1:3` fee-to-fine ratio, `4×` total deadweight loss).
- `1,076` of `1,120` participants played both `N` and `P` (within-subject matched); `44` participants in Zurich played `P` only. Order (`secseq = 0` vs `1`) is tested explicitly.

## 3. Data Dictionary (`HerrmannThoeniGaechterDATA.csv`, 22 Columns)

| Column | Type | Meaning |
|---|---|---|
| `sessionid`, `groupid`, `mgroupid`, `subjectid` | ID | Session, 4-player group, independent matching group (`288`), and participant (`1,120`) IDs |
| `p` | Categorical | `N-experiment` (no punishment) or `P-experiment` (peer punishment) |
| `secseq` | Binary | `0` = first 10-round sequence, `1` = second 10-round sequence |
| `city` | Categorical | One of `16` cities globally |
| `period` | Integer | Round number `1` to `10` |
| `senderscontribution` | Numeric | Focal player's contribution `c_i` (0–20 tokens) |
| `otherscontribution` | Numeric | Paired peer's contribution `c_j` (3 dyadic rows per player-period) |
| `punishment` | Numeric | Punishment points sent by focal player to paired peer (`NaN` in `N`) |
| `recpun` | Numeric | Total punishment points received by focal player in that round (`NaN` in `N`) |
| `civic` | Numeric | World Values Survey civic cooperation norm index (missing for Muscat) |
| `ruleoflaw` | Numeric | World Bank Rule of Law institutional indicator |
| `female`, `age`, `numknown`, `singlechild`, `ageu21`, `urbanbackground`, `middleclass`, `membership` | Demo | Participant background survey variables (some missingness across sessions) |

## 4. Data Quality Audit & Cleaning Decisions

- **Raw CSV quirks:** The original CSV contains **3 metadata preamble rows** and **6 empty trailing columns**. Reading with `skiprows=3` and dropping all-null columns yields exact shape **`(65,880, 22)`** matching the Stata `.dta` archive.
- **Exact dyadic balance:** Every `(subjectid, p, period)` has exactly **3** peer dyad rows (`21,960` player-periods).
- **Missingness audit:**
  - `punishment` & `recpun`: `32,280` nulls = exactly 100% of `N-experiment` dyads (set to `0.0` at player-period level).
  - `civic`: `3,120` nulls = 100% of **Muscat** (World Values Survey unavailable); correlations using `civic` report `n = 15` cities transparently.
  - Demographic fields have partial missingness and are excluded from core payoff calculations.
- **Sensitivity checks:** Full sample (`1,120`) vs within-subject matched (`1,076`) produce nearly identical deltas (`contrib: +4.46 vs +4.39`; `payoff: -4.18 vs -4.29`), and sequence order (`secseq = 0` vs `1`) shows stable P-experiment payoffs (`21.11` vs `21.08`).

## 5. Clustering & Classification Methodology

- **Dyad classification:** Following Herrmann et al. (2008), a punishment point is **antisocial** when `otherscontribution >= senderscontribution` (targeting an equal or higher contributor) and **prosocial** when `otherscontribution < senderscontribution` (targeting a lower contributor).
- **Participant archetypes (MECE, `n = 1,120`):**
  1. `Antisocial Retaliator`: mean antisocial punishment `>= 0.15` tokens/dyad.
  2. `Prosocial Enforcer`: mean contribution `>= 14`, mean prosocial punishment `> 0`, antisocial `< 0.15`.
  3. `Civic Cooperator`: mean contribution `>= 14`, zero prosocial punishment, antisocial `< 0.15`.
  4. `Passive / Opportunistic`: mean contribution `< 14`, antisocial `< 0.15`.
- Standardized **K-Means (`k = 4`)** yields mean silhouette **`0.4345`**, confirming real behavioral separation behind these interpretable threshold rules.
