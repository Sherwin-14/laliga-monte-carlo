select
    standings.position,
    teams.team_name,
    teams.team_crest,
    standings.played_games,
    standings.won,
    standings.draw,
    standings.lost,
    standings.goals_for,
    standings.goals_against,
    standings.goal_difference,
    standings.points,
    standings.form
from {{ ref('fct_standings') }} standings
left join {{ ref('dim_teams') }} teams on standings.team_key = teams.team_key
order by standings.position
