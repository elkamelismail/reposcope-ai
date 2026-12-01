{% snapshot issues_snapshot %}
{{ config(
    target_schema=var('datasets')['snapshots'],
    unique_key='issue_id',
    strategy='check',
    check_cols=['state', 'title', 'milestone_id']
) }}
select issue_id, repository_id, state, title, milestone_id,
       collected_at as source_collected_at
from {{ ref('issues') }}
{% endsnapshot %}
