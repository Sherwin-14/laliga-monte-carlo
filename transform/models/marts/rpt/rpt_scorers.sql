with scorers as (
    select
        fct_scorers.player_key,
        fct_scorers.team_key,
        fct_scorers.goals,
        fct_scorers.penalties,
        fct_scorers.elo,
        fct_scorers.market_value,
        players.player_name,
        players.position,
        players.nationality,
        players.age,
        teams.team_name
    from {{ ref('fct_scorers') }} fct_scorers
    left join {{ ref('dim_players') }} players on fct_scorers.player_key = players.player_key
    left join {{ ref('dim_teams') }} teams on fct_scorers.team_key = teams.team_key
),

ranked as (
    select
        *,
        row_number() over (
            order by goals desc, player_name asc
        ) as scorer_rank
    from scorers
)

select
    scorer_rank,
    player_key,
    player_name,
    team_name,
    position,
    nationality,
    age,
    goals,
    penalties,
    elo,
    market_value
from ranked
