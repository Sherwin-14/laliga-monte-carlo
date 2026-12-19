-- Transfer opportunities fact: one row per verified scorer and destination
-- club from PlayerElo's opportunities shortlist, keyed by the player and
-- destination club dimension surrogate keys. Carries every PlayerElo
-- opportunity factor (weight, value, contribution) alongside the flags,
-- reasons, capacity, and ranking.
with opportunities as (
    select * from {{ ref('stg_playerelo__opportunities') }}
),

players as (
    select
        player_key,
        fdorg_player_id
    from {{ ref('dim_players') }}
),

teams as (
    select
        team_key,
        playerelo_team_id
    from {{ ref('dim_teams') }}
    where playerelo_team_id is not null
)

select
    players.player_key,
    teams.team_key as club_key,
    opportunities.playerelo_player_id,
    opportunities.playerelo_team_id,
    opportunities.opportunity_rank,
    opportunities.score,
    opportunities.fit_score,
    opportunities.affordability,
    opportunities.capacity,
    opportunities.affordability_label,
    opportunities.classification,
    opportunities.open_slot,
    opportunities.weak_starter,
    opportunities.role_label,
    opportunities.reasons,
    opportunities.reason,
    opportunities.step,
    opportunities.band,
    opportunities.success_fit_weight,
    opportunities.success_fit_value,
    opportunities.success_fit_contribution,
    opportunities.level_fit_weight,
    opportunities.level_fit_value,
    opportunities.level_fit_contribution,
    opportunities.gap_weight,
    opportunities.gap_value,
    opportunities.gap_contribution,
    opportunities.role_fit_weight,
    opportunities.role_fit_value,
    opportunities.role_fit_contribution,
    opportunities.playing_time_weight,
    opportunities.playing_time_value,
    opportunities.playing_time_contribution,
    opportunities.style_weight,
    opportunities.style_value,
    opportunities.style_contribution,
    opportunities.opportunity_player_age,
    opportunities.opportunity_player_position,
    opportunities.opportunity_player_current_club,
    opportunities.opportunity_player_current_club_id,
    opportunities.opportunity_player_elo,
    opportunities.opportunity_player_value,
    opportunities.opportunity_player_estimated_value,
    opportunities.opportunity_player_league,
    opportunities.meta_n_clubs,
    opportunities.meta_generated_label,
    opportunities.meta_knob,
    opportunities.meta_knob_label,
    opportunities.disclaimer
from opportunities
left join players
    on opportunities.fdorg_player_id = players.fdorg_player_id
left join teams
    on opportunities.playerelo_team_id = teams.playerelo_team_id
