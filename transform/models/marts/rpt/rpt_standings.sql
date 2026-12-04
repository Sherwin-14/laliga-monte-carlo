with current_season as (
    select max(season) as season
    from {{ ref('fct_matches') }}
),

-- Every finished match, once from each team's perspective, as a single-letter
-- result (W/D/L).
team_results as (
    select
        home_team_id as team_id,
        utc_date,
        case
            when winner = 'HOME_TEAM' then 'W'
            when winner = 'AWAY_TEAM' then 'L'
            else 'D'
        end as result
    from {{ ref('fct_matches') }}
    where season = (select season from current_season)
      and status = 'FINISHED'

    union all

    select
        away_team_id as team_id,
        utc_date,
        case
            when winner = 'AWAY_TEAM' then 'W'
            when winner = 'HOME_TEAM' then 'L'
            else 'D'
        end as result
    from {{ ref('fct_matches') }}
    where season = (select season from current_season)
      and status = 'FINISHED'
),

last_five as (
    select
        team_id,
        result,
        row_number() over (partition by team_id order by utc_date desc) as rn
    from team_results
),

-- The last five results per team, oldest first (left-to-right).
form as (
    select
        team_id,
        string_agg(result, '' order by rn desc) as form
    from last_five
    where rn <= 5
    group by team_id
)

select
    standings.position,
    teams.team_name,
    teams.team_crest,
    standings.played_games,
    standings.won,
    standings.draw,
    standings.lost,
    standings.goals_for,
    standings.goals_against,
    standings.goal_difference,
    standings.points,
    form.form
from {{ ref('fct_standings') }} standings
left join {{ ref('dim_teams') }} teams on standings.team_id = teams.team_id
left join form on standings.team_id = form.team_id
order by standings.position
