-- Standings fact: one row per team with the current table's measures plus
-- recent form (last five results), keyed by the team dimension surrogate key.
-- Team name/crest live in dim_teams and are joined in by the reports.
with team_results as (
    select
        home_team_id as team_id,
        utc_date,
        case
            when winner = 'HOME_TEAM' then 'W'
            when winner = 'AWAY_TEAM' then 'L'
            else 'D'
        end as result
    from {{ ref('stg_fdorg__matches') }}
    where status = 'FINISHED'

    union all

    select
        away_team_id as team_id,
        utc_date,
        case
            when winner = 'AWAY_TEAM' then 'W'
            when winner = 'HOME_TEAM' then 'L'
            else 'D'
        end as result
    from {{ ref('stg_fdorg__matches') }}
    where status = 'FINISHED'
),

last_five as (
    select
        team_id,
        result,
        row_number() over (partition by team_id order by utc_date desc) as rn
    from team_results
),

form as (
    select
        team_id,
        string_agg(result, '' order by rn desc) as form
    from last_five
    where rn <= 5
    group by team_id
)

select
    {{ surrogate_key('standings.team_id') }} as team_key,
    standings.position,
    standings.played_games,
    standings.won,
    standings.draw,
    standings.lost,
    standings.points,
    standings.goals_for,
    standings.goals_against,
    standings.goal_difference,
    form.form
from {{ ref('stg_fdorg__standings') }} standings
left join form on standings.team_id = form.team_id
