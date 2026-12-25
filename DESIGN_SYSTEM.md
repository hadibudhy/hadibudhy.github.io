# Portfolio design system — Swiss Editorial Research Monograph

The portfolio adopts an editorial research-monograph system aligned directly with the data visualization palette (`CHART_STYLE_GUIDE.md`). Every surface avoids decorative clutter in favor of hairline structure, deliberate typographic hierarchy, and decision-first analytical framing.

## Type and color

| Element | Treatment |
|---|---|
| Page canvas & subtle wash | Warm archival paper `#F8F7F3` and stone `#F1EFE9` |
| Plates & chart frames | Crisp white `#FFFFFF` with `#FAFAF8` chart mats and `1px` `#D6DCE0` hairline borders |
| Headings & display | `Newsreader` (bundled via `next/font/google`, optical serif with italic emphasis) in `#182228` |
| Body & prose | Locally hosted `IBM Plex Sans` (`16px` UI, `1.04rem` monograph prose capped at `68ch`) |
| Labels, indices & tabular numerals | Locally hosted `IBM Plex Mono` (`tabular-nums` across metrics, ledger rows, and axes) |
| Primary action & analytical links | Prussian slate `#1D526B` (harmonizing with chart accent `#225B73`) |
| Editorial emphasis & decision cues | Terracotta `#A84628` (harmonizing with chart highlight `#B45435`) |
| Dark empirical plates | `#152229` slate canvas with `#7EC4DC` data series and `#F0B96B` selection guide (no glow halos) |

## Layout and interaction

- Main shell width is `min(100% - 3rem, 76rem)`. Case study monographs cap prose at `68ch` beside a sticky `15.5rem` right rail.
- Homepage architecture pairs an asymmetric Hero + interactive 12-month `RetailChart` specimen with a curated Flagship Dossier (1 full-width lead spread, balanced 2×3 visual plates, compact 6-row ledger for remaining featured studies), a 2×3 Capabilities Matrix with live counts, 4 numbered Working Standards, and a dark Contact Colophon.
- Project cards lead with capability, domain, optional `Flagship` indicator, and structured **Problem → Discovery → Decision** briefs before tooling metadata.
- The library retains two accessible labeled menus with contextual match counts, URL query syncing, and a static no-JS fallback.
- Native `<details>` disclosures hold technical notes, tables scroll locally with keyboard focus, and `prefers-reduced-motion: reduce` disables smooth scrolling and transitions.

See [chart style guide](CHART_STYLE_GUIDE.md).
