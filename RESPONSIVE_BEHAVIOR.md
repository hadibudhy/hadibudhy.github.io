# Responsive behavior

| Width | Navigation | Homepage and projects | Case study |
|---|---|---|---|
| Up to 760px | Home mark, Projects, About and Contact | Stacked chart and single-column project list | Links above the text and inline figures |
| 761–960px | Full wordmark and navigation | Two columns with stacked chart controls | Links above the text |
| Above 960px | Sticky navigation | Two columns and inline chart controls | Sticky links beside the reading column |

Tables and code have their own scroll region. The page itself must fit the viewport. The figures keep their aspect ratio and have a separate caption and full-size link.

## Verification

Run `npm run build` and then `python scripts/test_export.py` with Playwright Chromium installed. The script serves only the local export and stops the server when it finishes.

The checks cover 320, 390, 768, 1024 and 1440 CSS pixels. They include the sitemap, legacy redirects, 404 page, heading structure, local targets, image decoding, disclosure controls, filter counts, keyboard and touch operation. The tests also exercise account comparisons and campaign spending scenarios. The script runs axe-core at 390px and 1440px. Physical-device and assistive-technology testing remain separate checks.
