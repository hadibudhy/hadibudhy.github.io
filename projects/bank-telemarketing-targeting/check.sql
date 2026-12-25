-- 1. Raw counts, duplicates, target, and sentinel checks
SELECT
    COUNT(*) AS raw_rows,
    COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM bank_raw)) AS exact_dups,
    SUM(CASE WHEN y = 'yes' THEN 1 ELSE 0 END) AS subs,
    ROUND(100.0 * AVG(CASE WHEN y = 'yes' THEN 1 ELSE 0 END), 2) AS conv_pct,
    COUNT(*) FILTER (WHERE pdays = 999) AS pdays_999,
    COUNT(*) FILTER (WHERE duration = 0) AS dur_zero,
    SUM(CASE WHEN duration = 0 AND y = 'yes' THEN 1 ELSE 0 END) AS dur_zero_subs
FROM bank_raw;

-- 2. Reconstructed chronological year summary (2008, 2009, 2010)
WITH numbered AS (
    SELECT
        *,
        ROW_NUMBER() OVER () AS rn,
        CASE month
            WHEN 'jan' THEN 1 WHEN 'feb' THEN 2 WHEN 'mar' THEN 3 WHEN 'apr' THEN 4
            WHEN 'may' THEN 5 WHEN 'jun' THEN 6 WHEN 'jul' THEN 7 WHEN 'aug' THEN 8
            WHEN 'sep' THEN 9 WHEN 'oct' THEN 10 WHEN 'nov' THEN 11 WHEN 'dec' THEN 12
        END AS mnum
    FROM bank_raw
),
wrapped AS (
    SELECT
        *,
        CASE WHEN mnum < LAG(mnum) OVER (ORDER BY rn) THEN 1 ELSE 0 END AS year_wrap
    FROM numbered
),
dated AS (
    SELECT
        *,
        2008 + SUM(year_wrap) OVER (ORDER BY rn) AS yr
    FROM wrapped
)
SELECT
    yr,
    COUNT(*) AS calls,
    SUM(CASE WHEN y = 'yes' THEN 1 ELSE 0 END) AS subs,
    ROUND(100.0 * AVG(CASE WHEN y = 'yes' THEN 1 ELSE 0 END), 2) AS conv_pct,
    ROUND(AVG(euribor3m), 3) AS avg_euribor,
    ROUND(AVG("nr.employed"), 1) AS avg_emp
FROM dated
GROUP BY yr
ORDER BY yr;

-- 3. Previous outcome and contact channel breakdown
SELECT
    poutcome,
    COUNT(*) AS calls,
    SUM(CASE WHEN y = 'yes' THEN 1 ELSE 0 END) AS subs,
    ROUND(100.0 * AVG(CASE WHEN y = 'yes' THEN 1 ELSE 0 END), 2) AS conv_pct
FROM bank_raw
GROUP BY poutcome
ORDER BY poutcome;

-- 4. Campaign band x year (Simpson's paradox verification)
WITH numbered AS (
    SELECT
        *,
        ROW_NUMBER() OVER () AS rn,
        CASE month
            WHEN 'jan' THEN 1 WHEN 'feb' THEN 2 WHEN 'mar' THEN 3 WHEN 'apr' THEN 4
            WHEN 'may' THEN 5 WHEN 'jun' THEN 6 WHEN 'jul' THEN 7 WHEN 'aug' THEN 8
            WHEN 'sep' THEN 9 WHEN 'oct' THEN 10 WHEN 'nov' THEN 11 WHEN 'dec' THEN 12
        END AS mnum
    FROM bank_raw
),
wrapped AS (
    SELECT
        *,
        CASE WHEN mnum < LAG(mnum) OVER (ORDER BY rn) THEN 1 ELSE 0 END AS year_wrap
    FROM numbered
),
dated AS (
    SELECT
        *,
        2008 + SUM(year_wrap) OVER (ORDER BY rn) AS yr,
        CASE
            WHEN campaign = 1 THEN '1'
            WHEN campaign = 2 THEN '2'
            WHEN campaign = 3 THEN '3'
            WHEN campaign <= 5 THEN '4-5'
            ELSE '6+'
        END AS camp_band
    FROM wrapped
)
SELECT
    yr,
    camp_band,
    COUNT(*) AS calls,
    SUM(CASE WHEN y = 'yes' THEN 1 ELSE 0 END) AS subs,
    ROUND(100.0 * AVG(CASE WHEN y = 'yes' THEN 1 ELSE 0 END), 2) AS conv_pct
FROM dated
GROUP BY yr, camp_band
ORDER BY yr, CASE camp_band WHEN '1' THEN 1 WHEN '2' THEN 2 WHEN '3' THEN 3 WHEN '4-5' THEN 4 ELSE 5 END;

-- 5. Expanding walk-forward evaluation window (2009-2010)
WITH numbered AS (
    SELECT
        *,
        ROW_NUMBER() OVER () AS rn,
        CASE month
            WHEN 'jan' THEN 1 WHEN 'feb' THEN 2 WHEN 'mar' THEN 3 WHEN 'apr' THEN 4
            WHEN 'may' THEN 5 WHEN 'jun' THEN 6 WHEN 'jul' THEN 7 WHEN 'aug' THEN 8
            WHEN 'sep' THEN 9 WHEN 'oct' THEN 10 WHEN 'nov' THEN 11 WHEN 'dec' THEN 12
        END AS mnum
    FROM bank_raw
),
wrapped AS (
    SELECT
        *,
        CASE WHEN mnum < LAG(mnum) OVER (ORDER BY rn) THEN 1 ELSE 0 END AS year_wrap
    FROM numbered
),
dated AS (
    SELECT
        *,
        2008 + SUM(year_wrap) OVER (ORDER BY rn) AS yr
    FROM wrapped
)
SELECT
    COUNT(DISTINCT (yr, mnum)) AS eval_months,
    COUNT(*) AS eval_calls,
    SUM(CASE WHEN y = 'yes' THEN 1 ELSE 0 END) AS eval_subs,
    ROUND(100.0 * AVG(CASE WHEN y = 'yes' THEN 1 ELSE 0 END), 2) AS eval_conv_pct
FROM dated
WHERE yr >= 2009;
