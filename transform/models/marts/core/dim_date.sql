-- Date dimension: one row per calendar date spanning every match in the match
-- history, using the Spain local date (the same date the reports display from
-- match kickoffs). Derived from the data, never from the system clock.
with bounds as (
    select
        min(cast(utc_date at time zone 'Europe/Madrid' as date)) as min_date,
        max(cast(utc_date at time zone 'Europe/Madrid' as date)) as max_date
    from {{ ref('int_matches_unioned') }}
),

dates as (
    select
        cast(unnest(generate_series(min_date, max_date, interval 1 day)) as date) as date
    from bounds
)

select
    cast(strftime(date, '%Y%m%d') as integer) as date_key,
    date,
    cast(extract(year from date) as integer) as year,
    cast(extract(month from date) as integer) as month,
    cast(extract(day from date) as integer) as day,
    strftime(date, '%A') as day_name,
    dayofweek(date) in (0, 6) as is_weekend
from dates
