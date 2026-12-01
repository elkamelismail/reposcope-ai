-- Fail on invalid source dates or negative measures rather than hiding records.
select issue_id from {{ ref('issues') }}
where created_at > updated_at or comment_count < 0 or title is null or trim(title) = ''
   or (state = 'closed' and (closed_at is null or closed_at < created_at or closed_at > updated_at))
   or (state = 'open' and closed_at is not null)
