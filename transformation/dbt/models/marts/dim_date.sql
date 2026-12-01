with bounds as (
  select coalesce(min(date(created_at)), current_date('UTC')) as first_day,
         greatest(current_date('UTC'), coalesce(max(date(updated_at)), current_date('UTC'))) as last_day
  from {{ ref('issues') }}
)
select day as date_key,
       extract(year from day) as year,
       extract(month from day) as month,
       extract(isoweek from day) as iso_week,
       extract(dayofweek from day) as day_of_week,
       date_trunc(day, week(monday)) as week_start
from bounds, unnest(generate_date_array(first_day, last_day)) as day
