with counts as (
  select (select count(*) from {{ ref('fct_issues') }}) as fact_count,
         (select count(*) from {{ ref('issues') }}) as curated_count
)
select * from counts where fact_count != curated_count
