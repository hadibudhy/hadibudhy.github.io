# Portfolio design system

The homepage pairs the candidate’s role and experience with a working example. The project library leads with the business question, measured result and tools. Each study makes the decision and its evidence accessible on the same page.

## Type and color

| Element | Treatment |
|---|---|
| Page and cards | Warm white `#f9f9f4` and white surfaces with `#d6ded6` borders |
| Headings | Georgia with a system serif fallback, dark green `#102f2a` |
| Body | Locally hosted IBM Plex Sans, default 16px, case copy up to 17.6px |
| Labels and axes | Locally hosted IBM Plex Mono, with mixed-case text for chart data |
| Actions and links | `#096353` with visible keyboard focus and text labels |
| Interactive graph | `#103f39` background, mint line and an outlined yellow selection with a dashed guide |

## Layout and interaction

- The main shell has a maximum width of 72rem. The case layout has a reading column and a sticky rail for links.
- On small screens, the rail moves before the content. Charts stay visible with captions and direct links to the original graphics.
- The retail chart reads 12 complete months of invoice data. Select sales, orders or customers and use touch, the pointer or arrow keys to inspect one month.
- The project library reads the same published Markdown as the sitemap. The homepage selects projects with `featured: true`. Each card pairs a technical capability with a business domain. The library uses two labeled menus and displays the number of matching studies. Case pages place links to related studies below the key finding.
- The site uses native disclosure controls for technical notes and local scrolling for tables. Reduced motion disables smooth scrolling.

See [responsive checks](RESPONSIVE_BEHAVIOR.md) and the [chart guide](CHART_STYLE_GUIDE.md).
