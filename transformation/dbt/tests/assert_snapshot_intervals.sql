with ordered as (
  select issue_id, dbt_valid_from, dbt_valid_to,
         lead(dbt_valid_from) over (partition by issue_id order by dbt_valid_from) as next_start
  from {{ ref('issues_snapshot') }}
)
select * from ordered
where (dbt_valid_to is not null and dbt_valid_to <= dbt_valid_from)
   or (next_start is not null and (dbt_valid_to is null or dbt_valid_to > next_start))
