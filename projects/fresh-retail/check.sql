-- DuckDB slices are 1-based and include the right endpoint.
-- No derived arrays from the Python preparation step enter this query.
create temporary table days as
select store_id, product_id, dt::date as d,
       list_sum(hours_stock_status[7:22]) as flags,
       case when flags between 1 and 15 then flags else 0 end as partial_hours,
       list_sum(hours_sale[7:22]) as volume
from raw;

create temporary table ranked as
with weekly as (
    select store_id as store, product_id as product,
           sum(partial_hours) filter (where d >= date '2024-06-26') as outcome,
           sum(partial_hours) filter (where d between date '2024-06-19' and date '2024-06-25') as p7,
           sum(partial_hours) filter (where d between date '2024-05-29' and date '2024-06-25') as p28,
           sum(flags) filter (where d between date '2024-06-19' and date '2024-06-25') as a7,
           countif(volume=0 and d between date '2024-06-19' and date '2024-06-25') as z7,
           sum(volume) filter (where d between date '2024-05-29' and date '2024-06-25') as prev_sales
    from days group by 1,2
), scores as (
    select *, row_number() over (partition by store order by p28 desc, tie) as local_rank,
           row_number() over (order by p28 desc, tie) as history_rank,
           row_number() over (order by model desc, tie) as model_rank,
           row_number() over (order by p7 desc, tie) as previous_rank,
           row_number() over (order by a7 desc, tie) as all_rank,
           row_number() over (order by z7 desc, tie) as zero_rank,
           row_number() over (order by outcome desc, tie) as oracle_rank
    from weekly join predictions using (store, product)
)
select * from scores;

-- Recreate each sales forecast using historical weekday joins.
create temporary table errors as
with forecast as (
    select cur.store_id, cur.product_id, cur.d, cur.flags, cur.volume,
           max(hist.volume) filter (where hist.d=cur.d-7) as lag7,
           avg(hist.volume) as mean4,
           coalesce(avg(hist.volume) filter (where hist.flags=0), avg(hist.volume)) as clear4
    from days cur join days hist
      on cur.store_id=hist.store_id and cur.product_id=hist.product_id
     and cur.d-hist.d in (7,14,21,28)
    where cur.d >= date '2024-06-26' and hist.d between date '2024-05-29' and date '2024-06-25'
    group by all
)
select * from forecast;
