select repository_id, full_name, repository_name, description, language,
       stars, forks, is_archived, repository_url, collected_at
from {{ ref('repositories') }}
