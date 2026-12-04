-- Transaction fact: one row per match across the current season and the three
-- before it, carrying team foreign keys (ids) only. Team names and crests live
-- in dim_teams and are joined in by the report marts.
select
    match_id,
    season,
    matchday,
    utc_date,
    status,
    home_team_id,
    away_team_id,
    home_goals,
    away_goals,
    winner
from {{ ref('int_matches_unioned') }}
