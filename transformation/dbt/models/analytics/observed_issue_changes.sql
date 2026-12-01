-- Question: Which status/title/milestone transitions have our dbt snapshots observed?
-- Starts at the first snapshot; intermediate changes between builds may be missed.
with history as (
  select *, row_number() over (partition by issue_id order by dbt_valid_from) as version_number,
         lag(state) over (partition by issue_id order by dbt_valid_from) as previous_state,
         lag(title) over (partition by issue_id order by dbt_valid_from) as previous_title,
         lag(milestone_id) over (partition by issue_id order by dbt_valid_from) as previous_milestone_id
  from {{ ref('issues_snapshot') }}
)
select h.dbt_scd_id as change_id, h.issue_id, r.full_name as repository, h.previous_state, h.state,
       h.previous_title, h.title, h.previous_milestone_id, h.milestone_id,
       h.dbt_valid_from as change_observed_at
from history h join {{ ref('dim_repository') }} r using (repository_id)
where h.version_number > 1
