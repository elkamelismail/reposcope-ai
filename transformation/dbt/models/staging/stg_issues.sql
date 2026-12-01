select
  {{ observation_key() }} as observation_id,
  run_id, collected_at, source_updated_at,
  entity_id as issue_id, repository as repository_full_name,
  safe_cast(json_value(payload, '$.number') as int64) as issue_number,
  trim(json_value(payload, '$.title')) as title,
  lower(json_value(payload, '$.state')) as state,
  safe_cast(json_value(payload, '$.comments') as int64) as comment_count,
  safe_cast(json_value(payload, '$.user.id') as int64) as source_author_id,
  json_value(payload, '$.user.login') as author_login,
  json_value(payload, '$.user.type') as author_type,
  safe_cast(json_value(payload, '$.milestone.id') as int64) as source_milestone_id,
  safe_cast(json_value(payload, '$.created_at') as timestamp) as created_at,
  safe_cast(json_value(payload, '$.updated_at') as timestamp) as updated_at,
  safe_cast(json_value(payload, '$.closed_at') as timestamp) as closed_at,
  json_value(payload, '$.html_url') as issue_url
from {{ source('github_raw', 'issues') }}
