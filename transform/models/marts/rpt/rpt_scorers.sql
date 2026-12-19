with scorers as (
    select
        fct_scorers.player_id,
        fct_scorers.team_id,
        fct_scorers.goals,
        fct_scorers.assists,
        fct_scorers.penalties,
        players.player_name,
        players.nationality,
        players.age,
        teams.team_name
    from {{ ref('fct_scorers') }} fct_scorers
    left join {{ ref('dim_players') }} players on fct_scorers.player_id = players.player_id
    left join {{ ref('dim_teams') }} teams on fct_scorers.team_id = teams.team_id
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
    player_name,
    team_name,
    nationality,
    age,
    goals,
    penalties
from ranked
