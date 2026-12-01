select author_id, author_login, author_type
from {{ ref('issues') }}
where author_id != -1
qualify row_number() over (
  partition by author_id order by updated_at desc, collected_at desc, issue_id desc
) = 1
union all
select -1, 'Unknown author', 'Unknown'
