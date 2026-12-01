-- Question: What is the latest status mix of the issues we have collected?
-- This is observed coverage, not the complete repository backlog.
select r.repository_id, r.full_name as repository,
       count(i.issue_id) as observed_issues,
       countif(i.state = 'open') as observed_open_issues,
       countif(i.state = 'closed') as observed_closed_issues,
       max(i.last_collected_at) as last_collected_at
from {{ ref('dim_repository') }} r
left join {{ ref('fct_issues') }} i using (repository_id)
group by r.repository_id, r.full_name
