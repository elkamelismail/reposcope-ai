select repository_id from {{ ref('repositories') }} where stars < 0 or forks < 0
