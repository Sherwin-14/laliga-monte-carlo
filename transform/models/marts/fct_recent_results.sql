with matches as (
    select * from {{ ref('stg_fdorg__matches') }}
),

-- A matchday is "complete" only when every one of its matches has finished.
-- This avoids showing a half-played matchday when the snapshot is mid-weekend.
complete_matchdays as (
    select matchday
    from matches
    group by matchday
    having count(*) = sum(case when status = 'FINISHED' then 1 else 0 end)
),

latest_complete as (
    select max(matchday) as matchday
    from complete_matchdays
)

select
    matchday,
    cast(utc_date at time zone 'Europe/Madrid' as date) as match_date,
    home_team_name,
    home_team_crest,
    away_team_name,
    away_team_crest,
    cast(home_goals as varchar) || ' - ' || cast(away_goals as varchar) as score
from matches
where matchday = (select matchday from latest_complete)
  and status = 'FINISHED'
order by utc_date
