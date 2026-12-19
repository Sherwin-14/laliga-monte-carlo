with upcoming as (
    select *
    from {{ ref('fct_matches') }}
    where is_next_matchday
),

localised as (
    select
        *,
        utc_date at time zone 'Europe/Madrid' as kickoff_madrid_ts,
        utc_date at time zone 'UTC' as kickoff_utc_ts
    from upcoming
)

select
    localised.status,
    cast(localised.kickoff_madrid_ts as date) as match_date,
    strftime(localised.kickoff_madrid_ts, '%H:%M') as kickoff_madrid,
    strftime(localised.kickoff_utc_ts, '%H:%M') as kickoff_utc,
    home.team_name as home_team_name,
    home.team_crest as home_team_crest,
    away.team_name as away_team_name,
    away.team_crest as away_team_crest
from localised
left join {{ ref('dim_teams') }} home on localised.home_team_key = home.team_key
left join {{ ref('dim_teams') }} away on localised.away_team_key = away.team_key
order by match_date, kickoff_madrid
