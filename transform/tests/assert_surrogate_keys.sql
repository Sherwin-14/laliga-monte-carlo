{{ config(severity='error') }}

with failures as (
    select
        'dim_teams' as model_name,
        count(*) as failing_rows
    from {{ ref('dim_teams') }}
    where (
            fdorg_team_id is not null
            and team_key is distinct from {{ surrogate_key('fdorg_team_id') }}
        )
        or (
            fdorg_team_id is null
            and (
                playerelo_team_id is null
                or team_key is distinct from md5(
                    'playerelo:' || cast(playerelo_team_id as varchar)
                )
            )
        )

    union all

    select
        'dim_players',
        count(*)
    from {{ ref('dim_players') }}
    where player_key is distinct from {{ surrogate_key('fdorg_player_id') }}

    union all

    select
        'dim_date',
        count(*)
    from {{ ref('dim_date') }}
    where date_key is distinct from cast(strftime(date, '%Y%m%d') as integer)

    union all

    select
        'fct_matches',
        count(*)
    from {{ ref('fct_matches') }} fact
    join {{ ref('int_matches_unioned') }} source
        on fact.match_id = source.match_id
    where fact.match_key is distinct from {{ surrogate_key('fact.match_id') }}
       or fact.home_team_key is distinct from {{ surrogate_key('source.home_team_id') }}
       or fact.away_team_key is distinct from {{ surrogate_key('source.away_team_id') }}
       or fact.match_date_key is distinct from cast(
           strftime(source.utc_date at time zone 'Europe/Madrid', '%Y%m%d')
           as integer
       )

    union all

    select
        'fct_standings',
        count(*)
    from {{ ref('fct_standings') }} fact
    left join {{ ref('stg_fdorg__standings') }} source
        on fact.team_key = {{ surrogate_key('source.team_id') }}
    where source.team_id is null

    union all

    select
        'fct_scorers',
        count(*)
    from {{ ref('fct_scorers') }} fact
    left join {{ ref('stg_fdorg__scorers') }} source
        on fact.player_key = {{ surrogate_key('source.player_id') }}
       and fact.team_key = {{ surrogate_key('source.team_id') }}
       and fact.goals is not distinct from source.goals
       and fact.penalties is not distinct from source.penalties
    where source.player_id is null
)

select *
from failures
where failing_rows > 0
