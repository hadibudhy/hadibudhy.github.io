# Emergency department planning protocol

**Decision.** A regional operations team needs a four-week workload estimate for unplanned emergency attendances lasting more than four hours. Should it update attendance counts alone or also refresh each site’s delay rate?

## Priorities before comparison

1. Check cohort, calendar, repeated keys, missing values and threshold arithmetic. Stop on an invalid analysis panel. The previously profiled 2015 key collision falls outside the 158-week window.
2. Separate changes in attendance volume from changes in the conditional delay rate within sites. The two terms exhaust the count difference using midpoint weights. Split duration into four exclusive bands. Avoid inferring staffing or patient acuity.
3. Test useful forecasting rules on completed four-week periods. Evaluate the last 52 weeks separately from the preceding 52. Use the earlier 54 weeks as history. Leave a two-week reporting gap between features and each forecast.
4. Check severe delays, different lookback windows, site mix and reporting lag before proposing a shadow trial. Do not prescribe staffing levels or clinical policy from weekly aggregates.

## Tests

- H1. Within-site rate changes contribute more to the annual count change than volume. Require the rate term to have the sign of the overall change and the larger absolute magnitude. Check over-eight and over-twelve-hour counts separately.
- H2. Refreshing rates over eight available weeks improves pooled site-period WAPE versus both a trailing 52-week rate with the same volume forecast and a 52-week seasonal repeat. Require lower error in both evaluation years and a final paired site-bootstrap interval below zero against the annual-rate rule. Report conflicting evidence as inconclusive.
- H3. Even perfect future volume with the historical 52-week rate cannot match the eight-week forecast. Compare retrospectively in both years. This diagnostic cannot run at forecast time.

The thresholds and candidate windows are analyst choices. This is a retrospective design using one revised extract. No intervention or realized operational benefit is observed.
