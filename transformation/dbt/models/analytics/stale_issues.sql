-- Question: Which observed open issues have had no source update for at least 30 days?
-- A recent-updates collection may omit many stale issues; an empty result is not proof of none.
select i.issue_id, r.full_name as repository, i.title, i.issue_url, i.comment_count,
       date_diff(current_date('UTC'), date(i.updated_at), day) as days_since_update,
       i.updated_at, i.last_collected_at
from {{ ref('fct_issues') }} i
join {{ ref('dim_repository') }} r using (repository_id)
where i.state = 'open' and timestamp_diff(current_timestamp(), i.updated_at, day) >= 30
