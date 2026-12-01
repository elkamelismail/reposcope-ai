with latest as (
  select * from {{ ref('stg_issues') }}
  qualify row_number() over (
    partition by issue_id
    order by updated_at desc, collected_at desc, run_id desc
  ) = 1
)
select
  i.* except (observation_id), r.repository_id,
  coalesce(i.source_author_id, -1) as author_id,
  coalesce(i.source_milestone_id, -1) as milestone_id
from latest i
left join {{ ref('repositories') }} r on i.repository_full_name = r.full_name
