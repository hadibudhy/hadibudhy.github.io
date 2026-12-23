-- Independent DuckDB verification of NHS England turnover and benchmarking metrics.
-- Expects views/tables: t1_raw, b1_raw.

WITH national AS (
    SELECT
        PERIOD,
        MAX(CASE WHEN TYPE = 'Denominator at start of period' THEN CAST(FTE AS DOUBLE) END) AS fte_start,
        MAX(CASE WHEN TYPE = 'Denominator at end of period' THEN CAST(FTE AS DOUBLE) END) AS fte_end,
        MAX(CASE WHEN TYPE = 'Leavers' THEN CAST(FTE AS DOUBLE) END) AS fte_leavers
    FROM t1_raw
    WHERE NHSE_REGION_NAME = 'All NHSE regions'
      AND MAIN_STAFF_GROUP = 'All staff groups'
      AND STAFF_GROUP = 'All staff groups'
    GROUP BY PERIOD
)
SELECT
    PERIOD,
    ROUND((fte_start + fte_end) / 2.0, 1) AS fte_mean,
    ROUND(fte_leavers, 1) AS fte_leavers,
    ROUND(fte_leavers / ((fte_start + fte_end) / 2.0) * 100.0, 2) AS fte_rate_pct
FROM national
WHERE PERIOD IN ('202109 to 202209', '202409 to 202509', '202509 to 202609')
ORDER BY PERIOD;

WITH org_all AS (
    SELECT
        REPORTING_ORG_CODE,
        MAX(CLUSTER_GROUP) AS cluster_group,
        MAX(CASE WHEN TYPE = 'Denominator at start of period' THEN CAST(FTE AS DOUBLE) END) AS start_fte,
        MAX(CASE WHEN TYPE = 'Denominator at end of period' THEN CAST(FTE AS DOUBLE) END) AS end_fte
    FROM b1_raw
    WHERE STAFF_GROUP_1_NAME = 'All staff groups'
    GROUP BY REPORTING_ORG_CODE
),
matched_providers AS (
    SELECT REPORTING_ORG_CODE, cluster_group
    FROM org_all
    WHERE start_fte > 0 AND end_fte > 0 AND cluster_group <> 'Integrated Care Board'
),
org_sg AS (
    SELECT
        b.REPORTING_ORG_CODE,
        mp.cluster_group,
        b.STAFF_GROUP_1_NAME AS sg,
        (COALESCE(MAX(CASE WHEN b.TYPE = 'Denominator at start of period' THEN CAST(b.FTE AS DOUBLE) END), 0.0)
       + COALESCE(MAX(CASE WHEN b.TYPE = 'Denominator at end of period' THEN CAST(b.FTE AS DOUBLE) END), 0.0)) / 2.0 AS mean_fte,
        COALESCE(MAX(CASE WHEN b.TYPE = 'Leavers' THEN CAST(b.FTE AS DOUBLE) END), 0.0) AS leav_fte
    FROM b1_raw b
    JOIN matched_providers mp ON b.REPORTING_ORG_CODE = mp.REPORTING_ORG_CODE
    WHERE b.STAFF_GROUP_1_NAME <> 'All staff groups'
    GROUP BY b.REPORTING_ORG_CODE, mp.cluster_group, b.STAFF_GROUP_1_NAME
),
nat_sg AS (
    SELECT sg, SUM(leav_fte) / SUM(mean_fte) AS nat_rate
    FROM org_sg
    GROUP BY sg
)
SELECT
    o.cluster_group,
    COUNT(DISTINCT o.REPORTING_ORG_CODE) AS matched_orgs,
    ROUND(SUM(o.leav_fte) / SUM(o.mean_fte) * 100.0, 2) AS crude_rate_pct,
    ROUND(SUM(o.mean_fte * n.nat_rate) / SUM(o.mean_fte) * 100.0, 2) AS expected_rate_pct,
    ROUND((SUM(o.leav_fte) - SUM(o.mean_fte * n.nat_rate)) / SUM(o.mean_fte) * 100.0, 2) AS excess_pp
FROM org_sg o
JOIN nat_sg n ON o.sg = n.sg
GROUP BY o.cluster_group
ORDER BY crude_rate_pct DESC;
