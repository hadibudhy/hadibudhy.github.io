with metrics as (
    select * from {{ ref('mart_financial_metrics') }}
)
select fiscal_year
from metrics
where revenue <= 0
   or net_income is null
   or net_margin is null
   or abs(net_income / revenue - net_margin) > 0.0000001
   or year(period_end) <> fiscal_year
union all
select null where not exists (select 1 from metrics)
{% if target.name == 'ci' %}
-- A later filing includes an older comparative fact and an incomplete new period.
union all
select 2024 where not exists (
    select 1 from metrics
    where fiscal_year = 2024 and revenue = 245122000000 and net_income = 88136000000
      and accession = '0001193125-24-196456'
)
union all
select fiscal_year from metrics where fiscal_year = 2025
{% endif %}
