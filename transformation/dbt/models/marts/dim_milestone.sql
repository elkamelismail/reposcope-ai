select milestone_id, repository_full_name, milestone_number, title, state, due_at
from {{ ref('milestones') }}
union all
select -1, cast(null as string), cast(null as int64), 'No milestone', 'none', cast(null as timestamp)
