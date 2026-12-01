select
  {{ observation_key() }} as observation_id,
  run_id, collected_at, source_updated_at,
  entity_id as repository_id, repository as full_name,
  json_value(payload, '$.name') as repository_name,
  json_value(payload, '$.description') as description,
  json_value(payload, '$.language') as language,
  safe_cast(json_value(payload, '$.stargazers_count') as int64) as stars,
  safe_cast(json_value(payload, '$.forks_count') as int64) as forks,
  safe_cast(json_value(payload, '$.archived') as bool) as is_archived,
  json_value(payload, '$.html_url') as repository_url
from {{ source('github_raw', 'repositories') }}
