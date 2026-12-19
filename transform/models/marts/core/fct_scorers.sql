-- Scorers fact: one row per player with season-to-date scoring measures,
-- keyed by the player and team dimension surrogate keys. Player and team
-- attributes live in their dims; PlayerElo measures (elo, market_value in EUR
-- millions) are nullable enrichment, null when unresolved.
with scorers as (
    select * from {{ ref('stg_fdorg__scorers') }}
),

playerelo as (
    select * from {{ ref('stg_playerelo__players') }}
)

select
    {{ surrogate_key('scorers.player_id') }} as player_key,
    {{ surrogate_key('scorers.team_id') }} as team_key,
    scorers.goals,
    scorers.penalties,
    playerelo.elo,
    playerelo.estimated_value / 1000000.0 as market_value
from scorers
left join playerelo
    on scorers.player_id = playerelo.fdorg_player_id
