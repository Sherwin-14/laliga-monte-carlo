with finished as (
    select * from {{ ref('fct_matches') }}
    where status = 'FINISHED'
)

select
    finished.season,
    cast(finished.utc_date at time zone 'Europe/Madrid' as date) as match_date,
    finished.matchday,
    home.team_name as home_team_name,
    home.team_crest as home_team_crest,
    away.team_name as away_team_name,
    away.team_crest as away_team_crest,
    finished.home_goals,
    finished.away_goals,
    finished.winner
from finished
left join {{ ref('dim_teams') }} home on finished.home_team_key = home.team_key
left join {{ ref('dim_teams') }} away on finished.away_team_key = away.team_key
