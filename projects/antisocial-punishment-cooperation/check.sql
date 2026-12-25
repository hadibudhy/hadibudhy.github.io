-- Independent DuckDB SQL verification against Herrmann, Thoni & Gachter (2008) CSV.
WITH raw_dyads AS (
    SELECT
        sessionid,
        CAST(groupid AS INTEGER) AS groupid,
        CAST(mgroupid AS INTEGER) AS mgroupid,
        CAST(subjectid AS INTEGER) AS subjectid,
        p,
        CAST(secseq AS INTEGER) AS secseq,
        city,
        CAST(period AS INTEGER) AS period,
        CAST(senderscontribution AS DOUBLE) AS senderscontribution,
        CAST(otherscontribution AS DOUBLE) AS otherscontribution,
        TRY_CAST(punishment AS DOUBLE) AS punishment,
        TRY_CAST(recpun AS DOUBLE) AS recpun
    FROM read_csv('{RAW_CSV}', skip=3, header=true, all_varchar=true)
    WHERE sessionid IS NOT NULL AND sessionid != ''
),
pp AS (
    SELECT
        city, mgroupid, groupid, subjectid, p, period,
        FIRST(senderscontribution) AS contrib,
        SUM(otherscontribution) AS others_sum,
        CASE WHEN p = 'N-experiment' THEN 0.0 ELSE SUM(COALESCE(punishment, 0.0)) END AS pun_sent,
        CASE WHEN p = 'N-experiment' THEN 0.0 ELSE FIRST(COALESCE(recpun, 0.0)) END AS pun_rec
    FROM raw_dyads
    GROUP BY city, mgroupid, groupid, subjectid, p, period
),
payoffs AS (
    SELECT
        *,
        (20.0 - contrib + 0.4 * (contrib + others_sum) - pun_sent - 3.0 * pun_rec) AS net_payoff
    FROM pp
),
trans AS (
    SELECT
        contrib,
        others_sum / 3.0 AS others_mean,
        pun_rec,
        LEAD(contrib) OVER (PARTITION BY subjectid ORDER BY period) - contrib AS delta_contrib,
        LEAD(pun_sent) OVER (PARTITION BY subjectid ORDER BY period) AS next_pun_sent
    FROM payoffs
    WHERE p = 'P-experiment'
),
city_gain AS (
    SELECT
        city,
        AVG(CASE WHEN p = 'P-experiment' THEN net_payoff END)
          - AVG(CASE WHEN p = 'N-experiment' THEN net_payoff END) AS gain10,
        AVG(CASE WHEN p = 'P-experiment' AND period <= 5 THEN net_payoff END)
          - AVG(CASE WHEN p = 'N-experiment' AND period <= 5 THEN net_payoff END) AS gain_early,
        AVG(CASE WHEN p = 'P-experiment' AND period >= 6 THEN net_payoff END)
          - AVG(CASE WHEN p = 'N-experiment' AND period >= 6 THEN net_payoff END) AS gain_late
    FROM payoffs
    GROUP BY city
)
SELECT
    (SELECT COUNT(*) FROM raw_dyads) AS dyadic_rows,
    (SELECT COUNT(*) FROM pp) AS player_periods,
    (SELECT COUNT(DISTINCT subjectid) FROM pp) AS subjects_total,
    (SELECT COUNT(DISTINCT groupid) FROM pp) AS groups,
    (SELECT COUNT(DISTINCT mgroupid) FROM pp) AS matching_groups,
    (SELECT COUNT(DISTINCT city) FROM pp) AS cities,
    (SELECT ROUND(AVG(contrib), 2) FROM payoffs WHERE p = 'N-experiment') AS n_mean_contrib,
    (SELECT ROUND(AVG(contrib), 2) FROM payoffs WHERE p = 'P-experiment') AS p_mean_contrib,
    (SELECT ROUND(AVG(net_payoff), 2) FROM payoffs WHERE p = 'N-experiment') AS n_mean_payoff,
    (SELECT ROUND(AVG(net_payoff), 2) FROM payoffs WHERE p = 'P-experiment') AS p_mean_payoff,
    (SELECT COUNT(*) FROM city_gain WHERE gain10 < 0) AS cities_p_hurt_10r,
    (SELECT COUNT(*) FROM city_gain WHERE gain_early > 0) AS early_p_wins,
    (SELECT COUNT(*) FROM city_gain WHERE gain_late > 0) AS late_p_wins,
    (SELECT ROUND(4.0 * SUM(punishment), 1) FROM raw_dyads WHERE p = 'P-experiment' AND otherscontribution >= senderscontribution) AS total_anti_dwl_tokens,
    (SELECT ROUND(4.0 * SUM(punishment), 1) FROM raw_dyads WHERE p = 'P-experiment' AND otherscontribution < senderscontribution) AS total_pro_dwl_tokens,
    (SELECT COUNT(*) FROM trans WHERE delta_contrib IS NOT NULL) AS n_transitions,
    (SELECT ROUND(AVG(delta_contrib), 4) FROM trans WHERE delta_contrib IS NOT NULL AND contrib < others_mean AND pun_rec > 0) AS fr_pun_dc,
    (SELECT ROUND(AVG(delta_contrib), 4) FROM trans WHERE delta_contrib IS NOT NULL AND contrib >= others_mean AND pun_rec > 0) AS coop_pun_dc,
    (SELECT ROUND(AVG(next_pun_sent), 4) FROM trans WHERE delta_contrib IS NOT NULL AND contrib >= others_mean AND pun_rec > 0) AS coop_pun_next_pun,
    (SELECT ROUND(gain10, 2) FROM city_gain WHERE city = 'Boston') AS boston_gain,
    (SELECT ROUND(gain10, 2) FROM city_gain WHERE city = 'Muscat') AS muscat_gain;
