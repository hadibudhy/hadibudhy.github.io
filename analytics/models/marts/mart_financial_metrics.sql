{{ config(materialized='table') }}
-- A 10-K also reports prior periods. Its filing FY is not the year of every fact.
with annual_facts as (
    select *
    from {{ ref('stg_sec_company_facts') }}
    where fiscal_period = 'FY'
      and unit = 'USD'
      and form in ('10-K', '10-K/A')
      and date_diff('day', period_start, period_end) between 300 and 380
      and tag in ('Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'NetIncomeLoss')
), paired as (
    select
        year(period_end) as fiscal_year,
        period_start,
        period_end,
        accession,
        filed_date,
        coalesce(
            max(value) filter (where tag = 'Revenues'),
            max(value) filter (where tag = 'RevenueFromContractWithCustomerExcludingAssessedTax')
        ) as revenue,
        max(value) filter (where tag = 'NetIncomeLoss') as net_income
    from annual_facts
    group by period_start, period_end, accession, filed_date
    having revenue is not null and net_income is not null
)
select
    *,
    net_income / nullif(revenue, 0) as net_margin
from paired
qualify row_number() over (
    partition by fiscal_year order by period_end desc, filed_date desc nulls last, accession desc
) = 1
