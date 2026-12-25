---
title: "Why punishing cheaters can make everyone poorer"
date: 2026-12-25
capabilities:
  - data-analytics
  - data-science
  - business-intelligence
domains:
  - public-policy
  - operations
tags: ["Behavioral Science", "Game Theory", "Systems Thinking", "DuckDB", "Python"]
excerpt: "Peer fines lift teamwork 51% yet lower earnings in 13 cities."
problem: "Teams and online platforms often let people punish rule-breakers. Does the same fine system help every group earn more, or can revenge wipe out the benefit?"
result: "Peer fines lifted teamwork 50.8% yet cut average earnings 16.6% over 10 rounds. Unfair fines against good teammates destroyed 30,288 points (39.4% of all fines)."
decision: "Do not allow open peer-to-peer fines in low-trust groups. Use neutral, clear rules plus positive rewards. Test new rules for at least 10 rounds."
featured: true
published: true
caseId: antisocial-punishment-cooperation
kind: flagship
codePath: tree/master/projects/antisocial-punishment-cooperation
displayOrder: -8
evidenceManifest: /data/evidence/antisocial-punishment-cooperation.json
evidenceVisuals:
  - /images/antisocial-punishment-regime-gap.png
  - /images/antisocial-punishment-systems-game.png
  - /images/antisocial-punishment-dynamics.png
  - /images/antisocial-punishment-segments.png
header:
  teaser: /images/antisocial-punishment-regime-gap.png
---

## Summary

Teams, companies, and online communities often add fines to stop people from taking a free ride. The idea sounds simple: punish selfish behavior, and everyone will work harder together. I tested this idea using real choices from **1,120** people in **16** cities around the world.

The result is surprising. Allowing people to fine each other raised teamwork by **50.8%** (`8.79` to `13.25` points). Yet average take-home earnings **fell 16.6%** (`25.27` to `21.09` points). In **13 of 16** cities, the group ended up poorer because angry revenge fines destroyed the value they created.

## How the game worked

Researchers ran a **public goods game** — a simple group money game that tests trust and teamwork. Four strangers played together for **10 rounds**. In each round, every player got **20 points**.

Players chose how many points to put into a shared team pot. The game grew the pot by **1.6 times** and split it equally among all four players. If everyone kept all **20 points**, each person earned **20**. If everyone shared all **20 points**, each person earned **32**.

In the **no-fine** game, players could not punish anyone. In the **fine** game, players saw what others gave and could pay **1 point** to take **3 points** away from a teammate. Every fine destroys **4 points** in total from the group. The main question is simple: **when do peer fines help a group, and when do they hurt it?**

## The big surprise: teamwork went up, earnings went down

Across **21,960** player-rounds, adding fines clearly pushed people to share more (`+4.39` points on average for players who played both games). Still, total earnings dropped sharply (`-4.29` points per round).

![Dumbbell chart showing early losses versus late gains across 16 cities and 10-round earning paths for both city groups](/images/antisocial-punishment-regime-gap.png)

Looking only at the 10-round average hides an important **timing effect**. In the first half (**rounds 1–5**), only **1 of 16** cities made more money with fines (`Boston +0.23`). Most cities lost money early while trying to build order.

In the second half (**rounds 6–10**), **9 of 16** cities turned a profit (led by **Boston `+4.40`**, **Melbourne `+4.30`**, and **Nottingham `+3.76`**). Then came the last round. In **round 10**, players knew the game would end soon. Fines in the calmer cities more than doubled (`0.68` to `1.59` points), and only **7 of 16** cities stayed ahead.

## Two loops explain why cities split apart

Two opposite **feedback loops** (cycles where one action feeds the next) explain why the same rule worked in Boston but failed in Athens and Muscat.

In the **healthy loop** (9 cities), fines mostly hit low contributors. Those players shared more next round, so teammates needed fewer fines later (`1.71` down to `0.68` points by round 9).

In the **revenge loop** (7 cities), people used **antisocial punishment** — meaning they fined teammates who gave the same or *more* than they did. Good teammates then pulled back and fined others in return.

![Diagram comparing the healthy cooperation loop and the revenge loop next to the exact point table for the group game](/images/antisocial-punishment-systems-game.png)

Across all fine decisions, players burned **76,836 points**. Fines against low contributors burned **46,548 points** (**60.6%**). Unfair fines against good teammates burned **30,288 points** (**39.4%**). In **Athens** (**62.1%**) and **Muscat** (**52.3%**), most fines hit people who were actually helping the team.

## How people react after a fine

Tracking **10,080** back-to-back rounds shows a clear difference in how people respond.

- **Low contributors who got fined** raised what they gave next round by **`+3.01` points**. Those who were not fined raised it by only **`+1.39` points**.
- **Good teammates who got fined** cut what they gave next round by **`-1.52` points**. That drop is almost twice as big as when they were not fined (**`-0.81` points**).

![Bar chart showing next-round sharing changes after a fine next to a 16-city chart linking unfair fines to lost earnings](/images/antisocial-punishment-dynamics.png)

**Fines also spark payback from everyone.** After a fine, good teammates sent **`2.61` points** of fines next round instead of **`1.09`** (**`+139%`**). Low contributors jumped from **`1.11`** to **`2.27`**. In plain words, getting fined makes people want to hit back — whether the fine was fair or not.

*Possible reason:* People may view unfair fines as broken trust and lower their effort. Because the game only records choices (not feelings), this idea stays a possible explanation rather than a proven fact.

Across the **16** cities, higher unfair fines went hand in hand with bigger money losses (`r = -0.955`). Cities in countries with stronger legal systems (**Rule of Law**) had fewer unfair fines and better earnings.

## Four player types — and a reality check

Grouping all **1,120** players into four clear types shows why the two city groups behaved so differently. In the **revenge-heavy cities**, **49.4%** of players gave unfair fines, compared with **19.1%** in the **healthier cities** (**2.6 times more**). The reverse was true for fair rule-enforcers (**41.2%** in healthier cities vs **14.8%** in revenge-heavy cities).

![Chart comparing the four player types across both city groups next to a test removing unfair fines](/images/antisocial-punishment-segments.png)

What if we simply **banned unfair fines** against good teammates? Assuming everyone kept sharing the same amount, **healthier cities** would flip from **`-0.28`** to **`+0.97` points** earned per round.

However, **revenge-heavy cities** would still lose **`-4.84` points** per round (better than **`-9.55`**, yet still negative). Why? Even "fair" fines still burned **`5.52` points** per person every round when baseline trust was low. Stopping unfair fines helps, yet it is not enough on its own.

## Recommendation

Leaders who run teams, marketplaces, or online communities should **avoid open peer-to-peer fines in low-trust groups**. Use **neutral, rule-based checks** and **positive rewards** instead.

| Option | Decision | Reason |
|---|---|---|
| Open peer fines | Do not use | Hurts low-trust groups (`-9.55` points/round) and fuels payback |
| Ban unfair fines only | Not enough | Helps high-trust groups (`+0.97`), yet low-trust groups still lose (`-4.84`) |
| Neutral rules + positive rewards | **Use this** | Stops unfair targeting and avoids burning group value on fines |

**Simple rollout plan:**
- **Who leads it:** Trust and Safety Lead or Operations Manager.
- **Step 1:** Only allow penalties through neutral, clear rules for verified rule-breaking, with a fair way to appeal.
- **Step 2:** In new or low-trust groups, lean on rewards first (bonuses, better visibility, or thank-you perks) instead of fines.
- **Step 3:** Test new rules for **at least 10 cycles** with comparable teams. Stopping after 5 cycles hides late gains in healthier groups.
- **Safety brake:** Pause and redesign the rule if total earnings drop **more than 15%** and teamwork stops improving for **3 cycles in a row**.

## Limitations and takeaway

This data comes from university students playing a 10-round lab game with a strict **1-to-3** fine rule. Real workplaces have long-term reputations, managers, laws, and open chat. Also, the "ban unfair fines" test assumes people keep sharing the same amount. Real behavior might shift further.

**Key takeaway.** Before adding fines to improve teamwork, check who gets punished, whether revenge spreads, and whether the group actually ends up better off.

## Technical notes

### Statistical details and controls

- **Dataset:** Herrmann, Thoni & Gachter (2008), *Science* 319(5868): 1362–1367 (`doi:10.1126/science.1153808`), CC0 archive on Zenodo `4969858` (`65,880` dyadic rows, `21,960` player-periods, `1,120` subjects, `288` independent matching groups).
- **Matched sensitivity (`n = 1,076` playing both games):** Contribution gain `+4.39` (95% matching-group bootstrap CI `[+3.73, +5.06]`), net payoff change `-4.29` (`[-5.32, -3.25]`). Sequence order (`secseq = 0` vs `1`) produced stable P-experiment payoffs (`21.11` vs `21.08`).
- **Dynamic transition regression (`n = 10,080`, CR1 matching-group cluster SEs, controls: period, peer average, city fixed effects, `secseq`):**
  - `delta_contrib` interaction (`cooperator × punished`): **`-1.73`** (`SE = 0.27`, `t = -6.30`, `p < 0.001`).
  - `next_pun_sent` main effect (`punished`): **`+1.18`** (`SE = 0.19`, `t = 6.30`, `p < 0.001`). Interaction (`cooperator × punished`): **`-0.42`** (`t = -1.89`, `p = 0.059`, not statistically significant).
- **Cross-societal correlations:**
  - Antisocial punishment vs net payoff gain: `r = -0.955`, Spearman `ρ = -0.886` (`n = 16`).
  - World Bank Rule of Law vs antisocial punishment: `ρ = -0.568` (`n = 16`). Vs payoff gain: `ρ = +0.614` (`n = 16`).
  - WVS civic norms vs antisocial punishment: `r = -0.593` (`n = 15`, Muscat missing in WVS).
- **Behavioral clustering:** Four transparent MECE rules checked against standardized K-Means (`k = 4`, mean silhouette `0.4345`).

### Hypothesis results

| ID | Hypothesis | Measured result | Status |
|---|---|---|---|
| H1 | Fines lift sharing yet lower 10-round earnings | `+50.8%` sharing, `-16.6%` earnings, **13/16** cities hurt | Supported |
| H2 | More cities profit in rounds 6–10 than rounds 1–5 | **9/16** late vs **1/16** early (drops to **7/16** in round 10) | Supported |
| H3 | Fining good teammates flips next-round sharing negative | Interaction **`-1.73`** (`t = -6.30`, `p < 0.001`) | Supported |
| H4 | Unfair fines track loss and banning them suffices | `r = -0.955` **yes**, banning suffices **no** (revenge cities `-4.84`) | Partial |

### Verification and reproducible files

- **SQL verification:** `projects/antisocial-punishment-cooperation/check.py` ran DuckDB SQL directly against the raw CSV and verified **21/21 exact matches**.
- **Automated tests:** `analytics/tests/test_antisocial_punishment_cooperation.py` tests payoff math, dyad labels, MECE player types, missing-value Spearman correlation, and evidence manifests.
- **Source & docs:**
  - [Project Plan (`PLAN.md`)](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/antisocial-punishment-cooperation/PLAN.md)
  - [Setup Guide (`README.md`)](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/antisocial-punishment-cooperation/README.md)
  - [Research Design & Data Dictionary](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/antisocial-punishment-cooperation/docs/research-design-and-data-dictionary.md)
  - [Behavioral, Systems & Game Theory Brief](https://github.com/hadibudhy/hadibudhy.github.io/blob/master/projects/antisocial-punishment-cooperation/docs/behavioral-systems-game-theory.md)
  - [Published metrics JSON](/data/antisocial-punishment-cooperation-metrics.json)
  - [Evidence manifest JSON](/data/evidence/antisocial-punishment-cooperation.json)
