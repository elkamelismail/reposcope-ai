select
  {{ observation_key() }} as observation_id,
  run_id, collected_at, source_updated_at,
  entity_id as milestone_id, repository as repository_full_name,
  trim(json_value(payload, '$.title')) as title,
  lower(json_value(payload, '$.state')) as state,
  safe_cast(json_value(payload, '$.number') as int64) as milestone_number,
  safe_cast(json_value(payload, '$.due_on') as timestamp) as due_at
from {{ source('github_raw', 'milestones') }}
