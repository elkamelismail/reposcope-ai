select * except (observation_id)
from {{ ref('stg_milestones') }}
qualify row_number() over (
  partition by milestone_id
  order by coalesce(source_updated_at, collected_at) desc, collected_at desc, run_id desc
) = 1
