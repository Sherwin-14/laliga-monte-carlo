-- Scorers fact: one row per player with season-to-date scoring measures,
-- keyed by the player and team dimension surrogate keys. Player and team
-- attributes live in their dims and are joined in by the reports.
select
    {{ surrogate_key('player_id') }} as player_key,
    {{ surrogate_key('team_id') }} as team_key,
    goals,
    penalties
from {{ ref('stg_fdorg__scorers') }}
