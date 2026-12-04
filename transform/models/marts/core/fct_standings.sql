-- Standings fact: one row per team with the current table's measures, keyed by
-- team_id. Team name/crest live in dim_teams and are joined in by the reports.
select
    team_id,
    position,
    played_games,
    won,
    draw,
    lost,
    points,
    goals_for,
    goals_against,
    goal_difference
from {{ ref('stg_fdorg__standings') }}
