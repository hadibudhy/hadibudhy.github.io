-- Independent DuckDB SQL verification for the LSHTM Zambia pricing experiment.
-- Expects views/tables: phase1_raw, phase2_raw.

SELECT
    discount,
    COUNT(*) AS households,
    SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) AS purchased,
    ROUND(SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS uptake_pct,
    MIN(CAST(effective_price AS INTEGER)) AS min_eff_price,
    MAX(CAST(effective_price AS INTEGER)) AS max_eff_price
FROM phase2_raw
GROUP BY discount
ORDER BY discount;

SELECT
    SUM(CASE WHEN stated_wtp IS NULL OR TRIM(stated_wtp) = '' THEN 1 ELSE 0 END) AS missing_wtp,
    SUM(CASE WHEN outcome = 'Yes' AND (stated_wtp IS NULL OR TRIM(stated_wtp) = '') THEN 1 ELSE 0 END) AS missing_wtp_buyers,
    SUM(CASE WHEN outcome = 'No' AND TRY_CAST(stated_wtp AS INTEGER) = CAST(effective_price AS INTEGER) THEN 1 ELSE 0 END) AS non_buyers_eq_eff,
    SUM(CASE WHEN outcome = 'No' AND TRY_CAST(stated_wtp AS INTEGER) > CAST(effective_price AS INTEGER) THEN 1 ELSE 0 END) AS non_buyers_gt_eff,
    SUM(CASE WHEN outcome = 'Yes' AND TRY_CAST(stated_wtp AS INTEGER) < CAST(effective_price AS INTEGER) THEN 1 ELSE 0 END) AS buyers_lt_eff
FROM phase2_raw;

SELECT
    community,
    discount,
    COUNT(*) AS households,
    SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) AS purchased,
    ROUND(SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS uptake_pct
FROM phase2_raw
GROUP BY community, discount
ORDER BY community, discount;

SELECT
    discount,
    COUNT(*) AS households,
    SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) AS purchased,
    ROUND(SUM(CASE WHEN outcome = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS uptake_pct
FROM phase1_raw
GROUP BY discount
ORDER BY discount;
