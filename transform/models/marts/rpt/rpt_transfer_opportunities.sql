with opportunities as (
    select * from {{ ref('fct_transfer_opportunities') }}
),

players as (
    select
        player_key,
        player_name
    from {{ ref('dim_players') }}
),

clubs as (
    select
        team_key,
        team_name,
        team_crest
    from {{ ref('dim_teams') }}
),

ranked as (
    select
        opportunities.player_key,
        players.player_name,
        opportunities.club_key,
        clubs.team_name as club_name,
        clubs.team_crest as club_crest,
        row_number() over (
            partition by opportunities.player_key
            order by
                opportunities.fit_score desc,
                opportunities.opportunity_rank asc,
                clubs.team_name asc
        ) as fit_rank,
        opportunities.score,
        opportunities.fit_score,
        opportunities.classification,
        opportunities.step,
        opportunities.band,
        opportunities.reason
    from opportunities
    left join players
        on opportunities.player_key = players.player_key
    left join clubs
        on opportunities.club_key = clubs.team_key
)

select
    player_key,
    player_name,
    club_key,
    club_name,
    club_crest,
    fit_rank,
    score,
    fit_score,
    classification,
    step,
    band,
    reason
from ranked
order by player_name, fit_rank
