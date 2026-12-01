-- Grain: one issue, using its latest observed state.
select issue_id, repository_id, author_id, milestone_id, issue_number, title, issue_url,
       state, comment_count, created_at, updated_at, closed_at,
       date(created_at) as created_date_key,
       date(closed_at) as closed_date_key,
       if(state = 'closed', timestamp_diff(closed_at, created_at, second) / 3600.0, null)
         as hours_to_close,
       collected_at as last_collected_at
from {{ ref('issues') }}
