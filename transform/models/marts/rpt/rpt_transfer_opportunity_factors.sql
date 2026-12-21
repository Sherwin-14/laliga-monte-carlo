with opportunities as (
    select
        opportunities.player_key,
        players.player_name,
        opportunities.club_key,
        clubs.team_name as club_name,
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
        opportunities.style_contribution
    from {{ ref('fct_transfer_opportunities') }} opportunities
    left join {{ ref('dim_players') }} players
        on opportunities.player_key = players.player_key
    left join {{ ref('dim_teams') }} clubs
        on opportunities.club_key = clubs.team_key
),

factors as (
    select
        player_key,
        player_name,
        club_key,
        club_name,
        1 as factor_order,
        'Success fit' as factor_name,
        'success_fit' as factor_key,
        success_fit_weight as weight,
        success_fit_value as value,
        success_fit_contribution as contribution
    from opportunities

    union all

    select
        player_key,
        player_name,
        club_key,
        club_name,
        2,
        'Level fit',
        'level_fit',
        level_fit_weight,
        level_fit_value,
        level_fit_contribution
    from opportunities

    union all

    select
        player_key,
        player_name,
        club_key,
        club_name,
        3,
        'Squad gap',
        'gap',
        gap_weight,
        gap_value,
        gap_contribution
    from opportunities

    union all

    select
        player_key,
        player_name,
        club_key,
        club_name,
        4,
        'Role fit',
        'role_fit',
        role_fit_weight,
        role_fit_value,
        role_fit_contribution
    from opportunities

    union all

    select
        player_key,
        player_name,
        club_key,
        club_name,
        5,
        'Playing time',
        'playing_time',
        playing_time_weight,
        playing_time_value,
        playing_time_contribution
    from opportunities

    union all

    select
        player_key,
        player_name,
        club_key,
        club_name,
        6,
        'Style',
        'style',
        style_weight,
        style_value,
        style_contribution
    from opportunities
)

select
    player_key,
    player_name,
    club_key,
    club_name,
    factor_order,
    factor_key,
    factor_name,
    weight,
    value,
    contribution
from factors
order by player_name, club_key, factor_order
