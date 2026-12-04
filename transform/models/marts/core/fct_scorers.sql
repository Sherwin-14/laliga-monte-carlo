-- Scorers fact: one row per player with season-to-date scoring measures,
-- keyed by player_id and team_id. Player and team attributes live in their
-- dims and are joined in by the reports.
select
    player_id,
    team_id,
    goals,
    assists,
    penalties
from {{ ref('stg_fdorg__scorers') }}
