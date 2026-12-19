select
    recent.matchday,
    cast(recent.utc_date at time zone 'Europe/Madrid' as date) as match_date,
    home.team_name as home_team_name,
    home.team_crest as home_team_crest,
    away.team_name as away_team_name,
    away.team_crest as away_team_crest,
    cast(recent.home_goals as varchar) || ' - ' || cast(recent.away_goals as varchar) as score
from {{ ref('fct_matches') }} recent
left join {{ ref('dim_teams') }} home on recent.home_team_key = home.team_key
left join {{ ref('dim_teams') }} away on recent.away_team_key = away.team_key
where recent.is_latest_complete_matchday
order by recent.utc_date
