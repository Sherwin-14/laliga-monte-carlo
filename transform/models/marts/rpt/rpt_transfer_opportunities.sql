with opportunities as (
    select * from {{ ref('fct_transfer_opportunities') }}
),

players as (
    select
        player_key,
        player_name,
        player_image_url
    from {{ ref('dim_players') }}
),

clubs as (
    select
        team_key,
        team_name,
        team_crest
    from {{ ref('dim_teams') }}
)

select
    opportunities.player_key,
    players.player_name,
    players.player_image_url,
    opportunities.club_key,
    clubs.team_name as club_name,
    clubs.team_crest as club_crest,
    opportunities.score,
    opportunities.fit_score,
    opportunities.affordability,
    coalesce(opportunities.gap_contribution, 0) as other_adjustment,
    opportunities.classification,
    case opportunities.band
        when 'stap_omhoog' then 'Step up'
        when 'zijwaarts' then 'Sideways'
        when 'stap_terug' then 'Downgrade'
        else opportunities.band
    end as step_direction,
    opportunities.step,
    opportunities.reason
from opportunities
left join players
    on opportunities.player_key = players.player_key
left join clubs
    on opportunities.club_key = clubs.team_key
order by players.player_name, opportunities.score desc, clubs.team_name
