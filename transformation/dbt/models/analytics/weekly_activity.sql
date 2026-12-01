-- Question: When were the issues in our observed sample created and last closed?
-- Counts are incomplete for all-repository activity; repeat closure events are unavailable.
with events as (
  select repository_id, date_trunc(created_date_key, week(monday)) as week_start,
         1 as opened, 0 as closed from {{ ref('fct_issues') }}
  union all
  select repository_id, date_trunc(closed_date_key, week(monday)), 0, 1
  from {{ ref('fct_issues') }} where state = 'closed'
)
select to_hex(sha256(concat(cast(e.repository_id as string), ':', cast(e.week_start as string)))) as activity_id,
       e.repository_id, r.full_name as repository, e.week_start,
       sum(e.opened) as observed_issues_created, sum(e.closed) as observed_issues_last_closed
from events e join {{ ref('dim_repository') }} r using (repository_id)
group by e.repository_id, r.full_name, e.week_start
