-- Question: How long did currently closed issues in our observed sample take to close?
-- Median calculated exactly; this is not a measure of overall project quality.
with closed as (
  select repository_id, hours_to_close,
         percentile_cont(hours_to_close, 0.5) over (partition by repository_id) as median_hours_to_close
  from {{ ref('fct_issues') }} where state = 'closed'
)
select r.repository_id, r.full_name as repository,
       count(c.repository_id) as closed_issue_sample_size,
       max(c.median_hours_to_close) as median_hours_to_close,
       avg(c.hours_to_close) as average_hours_to_close
from {{ ref('dim_repository') }} r
left join closed c using (repository_id)
group by r.repository_id, r.full_name
