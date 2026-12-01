{% for entity in ['repositories', 'issues', 'milestones'] %}
select '{{ entity }}' as entity, run_id, repository, entity_id
from {{ source('github_raw', entity) }}
group by run_id, repository, entity_id having count(*) > 1
{% if not loop.last %}union all{% endif %}
{% endfor %}
