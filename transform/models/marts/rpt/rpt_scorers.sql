with scorers as (
    select
        fct_scorers.player_id,
        fct_scorers.team_id,
        fct_scorers.goals,
        fct_scorers.assists,
        fct_scorers.penalties,
        players.player_name,
        players.nationality,
        players.date_of_birth,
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
),

aged as (
    select
        scorer_rank,
        player_name,
        team_name,
        nationality,
        -- Whole-year age, birthday-aware (not a naive year difference).
        extract(year from current_date) - extract(year from date_of_birth)
            - case
                when extract(month from current_date) < extract(month from date_of_birth)
                  or (
                    extract(month from current_date) = extract(month from date_of_birth)
                    and extract(day from current_date) < extract(day from date_of_birth)
                  )
                then 1
                else 0
              end as age,
        goals,
        penalties
    from ranked
)

select
    scorer_rank,
    player_name,
    team_name,
    nationality,
    age,
    case
        when age < 21 then 'Under 21'
        when age between 21 and 25 then '21-25'
        when age between 26 and 30 then '26-30'
        else '31+'
    end as age_bracket,
    goals,
    penalties
from aged
