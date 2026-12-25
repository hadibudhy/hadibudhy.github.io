-- Independent DuckDB SQL verification against raw NYC TLC January 2025 files.
WITH calc AS (
    SELECT
        VendorID,
        payment_type,
        tpep_pickup_datetime,
        tpep_dropoff_datetime,
        trip_distance,
        passenger_count,
        store_and_fwd_flag,
        PULocationID,
        DOLocationID,
        fare_amount,
        extra,
        total_amount,
        congestion_surcharge,
        Airport_fee,
        cbd_congestion_fee,
        (COALESCE(fare_amount,0) + COALESCE(extra,0) + COALESCE(mta_tax,0)
         + COALESCE(tip_amount,0) + COALESCE(tolls_amount,0)
         + COALESCE(improvement_surcharge,0) + COALESCE(congestion_surcharge,0)
         + COALESCE(Airport_fee,0) + COALESCE(cbd_congestion_fee,0)) AS naive_sum,
        (COALESCE(fare_amount,0)
         + GREATEST(COALESCE(extra,0) - COALESCE(congestion_surcharge,0) - COALESCE(cbd_congestion_fee,0) - COALESCE(Airport_fee,0), 0)
         + COALESCE(mta_tax,0) + COALESCE(tip_amount,0) + COALESCE(tolls_amount,0)
         + COALESCE(improvement_surcharge,0) + COALESCE(congestion_surcharge,0)
         + COALESCE(Airport_fee,0) + COALESCE(cbd_congestion_fee,0)) AS norm_sum
    FROM read_parquet('{RAW_PARQUET}')
)
SELECT
    COUNT(*) AS total_rows,
    SUM(CASE WHEN payment_type = 0 THEN 1 ELSE 0 END) AS flex_fare_rows,
    SUM(CASE WHEN store_and_fwd_flag = 'Y' THEN 1 ELSE 0 END) AS delayed_upload_rows,
    SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-01' OR tpep_pickup_datetime >= TIMESTAMP '2025-02-01' THEN 1 ELSE 0 END) AS out_of_month_rows,
    SUM(CASE WHEN tpep_dropoff_datetime < tpep_pickup_datetime THEN 1 ELSE 0 END) AS negative_duration_rows,
    SUM(CASE WHEN EPOCH(tpep_dropoff_datetime - tpep_pickup_datetime) > 86400 THEN 1 ELSE 0 END) AS over_24h_rows,
    SUM(CASE WHEN trip_distance > 200 THEN 1 ELSE 0 END) AS over_200mi_rows,
    SUM(CASE WHEN fare_amount <= 0 OR total_amount <= 0 THEN 1 ELSE 0 END) AS nonpositive_money_rows,
    SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - naive_sum) > 0.02 THEN 1 ELSE 0 END) AS vendor1_naive_mismatch,
    SUM(CASE WHEN VendorID = 1 AND payment_type != 0 AND ABS(total_amount - norm_sum) > 0.02 THEN 1 ELSE 0 END) AS vendor1_norm_mismatch,
    SUM(CASE WHEN VendorID = 2 AND payment_type != 0 AND ABS(total_amount - naive_sum) <= 0.02 THEN 1 ELSE 0 END) AS vendor2_exact_match,
    SUM(CASE WHEN cbd_congestion_fee > 0 THEN 1 ELSE 0 END) AS cbd_positive_rows,
    SUM(CASE WHEN cbd_congestion_fee < 0 THEN 1 ELSE 0 END) AS cbd_reversal_rows,
    ROUND(SUM(COALESCE(cbd_congestion_fee, 0)), 2) AS cbd_net_revenue,
    SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-05' AND cbd_congestion_fee > 0 THEN 1 ELSE 0 END) AS cbd_pre_launch_rows,
    ROUND(SUM(CASE WHEN tpep_pickup_datetime < TIMESTAMP '2025-01-05' AND cbd_congestion_fee > 0 THEN cbd_congestion_fee ELSE 0 END), 2) AS cbd_pre_launch_amount,
    SUM(CASE WHEN PULocationID NOT IN (SELECT LocationID FROM read_csv_auto('{RAW_ZONES}'))
               OR DOLocationID NOT IN (SELECT LocationID FROM read_csv_auto('{RAW_ZONES}')) THEN 1 ELSE 0 END) AS unmapped_zone_rows
FROM calc;
