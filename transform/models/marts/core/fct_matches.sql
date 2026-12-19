-- Transaction fact: one row per match across the current season and the three
-- before it, carrying team foreign keys (ids) only. Two flags mark the match
-- sets the reports surface: the next matchday's fixtures and the latest
-- completed matchday's results.
with matches as (
    select * from {{ ref('int_matches_unioned') }}
),

current_season_matches as (
    select * from {{ ref('stg_fdorg__matches') }}
),

-- Confirmed fixtures only: scheduled or timed, with a kickoff date. Postponed,
-- suspended, cancelled or live matches are excluded from the upcoming window.
scheduled_fixtures as (
    select *
    from current_season_matches
    where status in ('SCHEDULED', 'TIMED')
      and utc_date is not null
),

-- The next matchday is the lowest matchday that still has a confirmed fixture.
-- Its round ends at the latest kickoff among that matchday's confirmed
-- fixtures, so an advanced or catch-up game moved into that window is shown
-- alongside it.
next_matchday as (
    select min(matchday) as matchday
    from scheduled_fixtures
),

next_round_end as (
    select max(utc_date) as utc_date
    from scheduled_fixtures
    where matchday = (select matchday from next_matchday)
),

-- Matches that count toward matchday completeness: finished matches plus
-- confirmed/live dated fixtures. Postponed, suspended, cancelled and undated
-- fixtures are ignored so one unplayable match can't block its matchday.
counted_matches as (
    select *
    from current_season_matches
    where status = 'FINISHED'
       or (
           status in ('SCHEDULED', 'TIMED', 'IN_PLAY', 'PAUSED')
           and utc_date is not null
       )
),

complete_matchdays as (
    select matchday
    from counted_matches
    group by matchday
    having count(*) = sum(case when status = 'FINISHED' then 1 else 0 end)
),

latest_complete_matchday as (
    select max(matchday) as matchday
    from complete_matchdays
),

flagged as (
    select
        current_season_matches.match_id,
        scheduled_fixtures.match_id is not null
            and scheduled_fixtures.utc_date <= (select utc_date from next_round_end)
            as is_next_matchday,
        current_season_matches.status = 'FINISHED'
            and current_season_matches.matchday = (select matchday from latest_complete_matchday)
            as is_latest_complete_matchday
    from current_season_matches
    left join scheduled_fixtures
        on current_season_matches.match_id = scheduled_fixtures.match_id
)

select
    {{ surrogate_key('matches.match_id') }} as match_key,
    matches.match_id,
    {{ surrogate_key('matches.home_team_id') }} as home_team_key,
    {{ surrogate_key('matches.away_team_id') }} as away_team_key,
    cast(
        strftime(matches.utc_date at time zone 'Europe/Madrid', '%Y%m%d')
        as integer
    ) as match_date_key,
    matches.season,
    matches.matchday,
    matches.utc_date,
    matches.status,
    matches.home_goals,
    matches.away_goals,
    matches.winner,
    coalesce(flagged.is_next_matchday, false) as is_next_matchday,
    coalesce(flagged.is_latest_complete_matchday, false) as is_latest_complete_matchday
from matches
left join flagged on matches.match_id = flagged.match_id
