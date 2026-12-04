with current_season as (
    select max(season) as season
    from {{ ref('fct_matches') }}
),

-- A matchday is "complete" only when every one of its matches has finished.
-- This avoids showing a half-played matchday when the snapshot is mid-weekend.
complete_matchdays as (
    select matchday
    from {{ ref('fct_matches') }}
    where season = (select season from current_season)
    group by matchday
    having count(*) = sum(case when status = 'FINISHED' then 1 else 0 end)
),

latest_complete as (
    select max(matchday) as matchday
    from complete_matchdays
),

recent as (
    select *
    from {{ ref('fct_matches') }}
    where season = (select season from current_season)
      and matchday = (select matchday from latest_complete)
      and status = 'FINISHED'
)

select
    recent.matchday,
    cast(recent.utc_date at time zone 'Europe/Madrid' as date) as match_date,
    home.team_name as home_team_name,
    home.team_crest as home_team_crest,
    away.team_name as away_team_name,
    away.team_crest as away_team_crest,
    cast(recent.home_goals as varchar) || ' - ' || cast(recent.away_goals as varchar) as score
from recent
left join {{ ref('dim_teams') }} home on recent.home_team_id = home.team_id
left join {{ ref('dim_teams') }} away on recent.away_team_id = away.team_id
order by recent.utc_date
