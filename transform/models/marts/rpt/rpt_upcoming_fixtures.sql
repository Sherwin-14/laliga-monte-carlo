with current_season as (
    select max(season) as season
    from {{ ref('fct_matches') }}
),

matches as (
    select *
    from {{ ref('fct_matches') }}
    where season = (select season from current_season)
),

upcoming as (
    select *
    from matches
    where status != 'FINISHED'
),

-- The next round is the matchday of the earliest upcoming kickoff. Driving this
-- off the kickoff date (not the matchday number) keeps it correct when the
-- schedule is rearranged: catch-up games from earlier matchdays, and fixtures
-- the source still labels with their original matchday even after moving them.
next_matchday as (
    select matchday
    from upcoming
    order by utc_date asc
    limit 1
),

localised as (
    select
        *,
        utc_date at time zone 'Europe/Madrid' as kickoff_madrid_ts,
        utc_date at time zone 'UTC' as kickoff_utc_ts
    from upcoming
)

select
    localised.matchday,
    localised.status,
    cast(localised.kickoff_madrid_ts as date) as match_date,
    strftime(localised.kickoff_madrid_ts, '%H:%M') as kickoff_madrid,
    strftime(localised.kickoff_utc_ts, '%H:%M') as kickoff_utc,
    home.team_name as home_team_name,
    home.team_crest as home_team_crest,
    away.team_name as away_team_name,
    away.team_crest as away_team_crest
from localised
left join {{ ref('dim_teams') }} home on localised.home_team_id = home.team_id
left join {{ ref('dim_teams') }} away on localised.away_team_id = away.team_id
where localised.matchday = (select matchday from next_matchday)
order by match_date, kickoff_madrid
