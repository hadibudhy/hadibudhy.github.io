-- 1. Raw, valid commercial, exclusion, duplicate, and headline revenue counts
WITH base AS (
    SELECT
        *,
        stays_in_weekend_nights + stays_in_week_nights AS nights,
        adults + COALESCE(TRY_CAST(children AS DOUBLE), 0) + babies AS guests,
        adr * (stays_in_weekend_nights + stays_in_week_nights) AS booked_rev,
        make_date(
            arrival_date_year,
            CASE arrival_date_month
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END,
            arrival_date_day_of_month
        ) AS arrival_date,
        CAST(reservation_status_date AS DATE) AS res_status_date
    FROM hotels_raw
)
SELECT
    COUNT(*) AS raw_rows,
    COUNT(*) FILTER (WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0) AS valid_rows,
    COUNT(*) FILTER (WHERE adr <= 0) AS adr_le_zero,
    COUNT(*) FILTER (WHERE adr > 1000) AS adr_gt_1000,
    COUNT(*) FILTER (WHERE nights = 0) AS zero_nights,
    COUNT(*) FILTER (WHERE guests = 0) AS zero_guests,
    ROUND(SUM(booked_rev) FILTER (WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0), 2) AS valid_booked_rev,
    ROUND(SUM(booked_rev) FILTER (WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0 AND is_canceled = 1), 2) AS valid_canceled_rev,
    ROUND(SUM(booked_rev) FILTER (
        WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0
          AND is_canceled = 1
          AND (arrival_date - res_status_date) <= 14
    ), 2) AS valid_late_cancel_rev
FROM base;

-- 2. Non Refund PMS artifact audit (raw dataset)
SELECT
    COUNT(*) AS nr_rows,
    SUM(is_canceled) AS nr_canceled,
    COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM hotels_raw WHERE deposit_type = 'Non Refund')) AS nr_exact_dups,
    COUNT(*) FILTER (WHERE country = 'PRT') AS nr_prt,
    COUNT(*) FILTER (WHERE market_segment IN ('Groups', 'Offline TA/TO')) AS nr_groups_offline
FROM hotels_raw
WHERE deposit_type = 'Non Refund';

-- 3. Market segment revenue exposure (valid commercial vs exact-dedup)
WITH keyed AS (
    SELECT
        *,
        stays_in_weekend_nights + stays_in_week_nights AS nights,
        adults + COALESCE(TRY_CAST(children AS DOUBLE), 0) + babies AS guests,
        adr * (stays_in_weekend_nights + stays_in_week_nights) AS booked_rev,
        make_date(
            arrival_date_year,
            CASE arrival_date_month
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END,
            arrival_date_day_of_month
        ) AS arrival_date,
        CAST(reservation_status_date AS DATE) AS res_status_date
    FROM hotels_raw
)
SELECT
    market_segment,
    COUNT(*) AS bookings,
    SUM(nights) AS nights,
    ROUND(SUM(booked_rev), 2) AS booked_rev,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN booked_rev ELSE 0 END), 2) AS canceled_rev,
    ROUND(SUM(CASE WHEN is_canceled = 1 AND (arrival_date - res_status_date) <= 14 THEN booked_rev ELSE 0 END), 2) AS late_cancel_rev,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancel_rate_pct
FROM keyed
WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0
GROUP BY market_segment
ORDER BY canceled_rev DESC;

-- 4. No Deposit lead-time bands (valid commercial)
WITH valid_nd AS (
    SELECT
        *,
        stays_in_weekend_nights + stays_in_week_nights AS nights,
        adults + COALESCE(TRY_CAST(children AS DOUBLE), 0) + babies AS guests,
        adr * (stays_in_weekend_nights + stays_in_week_nights) AS booked_rev,
        CASE
            WHEN lead_time <= 7 THEN '0-7d'
            WHEN lead_time <= 30 THEN '8-30d'
            WHEN lead_time <= 90 THEN '31-90d'
            WHEN lead_time <= 180 THEN '91-180d'
            ELSE '181d+'
        END AS lead_band
    FROM hotels_raw
    WHERE deposit_type = 'No Deposit'
)
SELECT
    lead_band,
    COUNT(*) AS bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancel_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN booked_rev ELSE 0 END), 2) AS canceled_rev
FROM valid_nd
WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0
GROUP BY lead_band
ORDER BY CASE lead_band
    WHEN '0-7d' THEN 1 WHEN '8-30d' THEN 2 WHEN '31-90d' THEN 3 WHEN '91-180d' THEN 4 ELSE 5
END;

-- 5. Temporal split & leakage audit counts
WITH base AS (
    SELECT
        *,
        stays_in_weekend_nights + stays_in_week_nights AS nights,
        adults + COALESCE(TRY_CAST(children AS DOUBLE), 0) + babies AS guests,
        make_date(
            arrival_date_year,
            CASE arrival_date_month
                WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
                WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
                WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
                WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
            END,
            arrival_date_day_of_month
        ) AS arrival_date,
        CAST(reservation_status_date AS DATE) AS res_status_date
    FROM hotels_raw
)
SELECT
    COUNT(*) FILTER (WHERE deposit_type = 'No Deposit' AND arrival_date < DATE '2017-01-01' AND res_status_date < DATE '2017-01-01') AS train_rows,
    ROUND(100.0 * AVG(is_canceled) FILTER (WHERE deposit_type = 'No Deposit' AND arrival_date < DATE '2017-01-01' AND res_status_date < DATE '2017-01-01'), 2) AS train_cancel_pct,
    COUNT(*) FILTER (WHERE deposit_type = 'No Deposit' AND arrival_date >= DATE '2017-01-01') AS test_rows,
    ROUND(100.0 * AVG(is_canceled) FILTER (WHERE deposit_type = 'No Deposit' AND arrival_date >= DATE '2017-01-01'), 2) AS test_cancel_pct,
    COUNT(*) FILTER (WHERE reserved_room_type <> assigned_room_type) AS room_changed_rows,
    ROUND(100.0 * AVG(is_canceled) FILTER (WHERE reserved_room_type <> assigned_room_type), 2) AS room_changed_cancel_pct,
    COUNT(*) FILTER (WHERE booking_changes > 0) AS booking_changes_rows,
    ROUND(100.0 * AVG(is_canceled) FILTER (WHERE booking_changes > 0), 2) AS booking_changes_cancel_pct
FROM base
WHERE adr > 0 AND adr <= 1000 AND nights > 0 AND guests > 0;
