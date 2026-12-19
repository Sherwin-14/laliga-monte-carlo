{{ config(severity='error') }}

-- Row-count and coverage contract checks in one singular test.
--   * La Liga has 20 clubs and 380 matches per season (20 clubs x 38 matchdays / 2).
--   * matches_history fetches the 3 prior seasons: 3 x 380 = 1140 rows, 3 seasons.
--   * scorers and dlt loads are variable in size, just must be non-empty.
--   * the seed and PlayerElo club load must both cover the 20 current clubs.
with expected as (
    select
        20 as clubs_per_season,
        380 as matches_per_season,
        3 as historical_seasons,
        20 as mapped_clubs
),

checks as (
    select
        'stg_fdorg__standings' as check_name,
        count(*) as actual_rows,
        (select clubs_per_season from expected) as expected_rows,
        false as at_least
    from {{ ref('stg_fdorg__standings') }}

    union all

    select
        'stg_fdorg__matches',
        count(*),
        (select matches_per_season from expected),
        false
    from {{ ref('stg_fdorg__matches') }}

    union all

    select
        'stg_fdorg__matches_history',
        count(*),
        (select matches_per_season * historical_seasons from expected),
        false
    from {{ ref('stg_fdorg__matches_history') }}

    union all

    select
        'stg_fdorg__matches_history seasons',
        count(distinct season),
        (select historical_seasons from expected),
        false
    from {{ ref('stg_fdorg__matches_history') }}

    union all

    select
        'stg_fdorg__scorers',
        count(*),
        1,
        true
    from {{ ref('stg_fdorg__scorers') }}

    union all

    select
        'stg_dlt__loads',
        count(*),
        1,
        true
    from {{ ref('stg_dlt__loads') }}

    union all

    select
        'seed_team_mapping',
        count(*),
        (select mapped_clubs from expected),
        false
    from {{ ref('seed_team_mapping') }}

    union all

    select
        'stg_playerelo__clubs',
        count(*),
        (select mapped_clubs from expected),
        false
    from {{ ref('stg_playerelo__clubs') }}

    union all

    select
        'standings teams missing from seed mapping',
        count(*),
        0,
        false
    from {{ ref('stg_fdorg__standings') }} standings
    left join {{ ref('seed_team_mapping') }} mapping
        on standings.team_id = mapping.fdorg_team_id
    where mapping.fdorg_team_id is null

    union all

    select
        'seeded clubs missing from PlayerElo clubs',
        count(*),
        0,
        false
    from {{ ref('seed_team_mapping') }} mapping
    left join {{ ref('stg_playerelo__clubs') }} clubs
        on mapping.playerelo_team_id = clubs.playerelo_team_id
    where clubs.playerelo_team_id is null

    union all

    select
        'PlayerElo clubs not in seed mapping',
        count(*),
        0,
        false
    from {{ ref('stg_playerelo__clubs') }} clubs
    left join {{ ref('seed_team_mapping') }} mapping
        on clubs.playerelo_team_id = mapping.playerelo_team_id
    where mapping.playerelo_team_id is null
)

select *
from checks
where (at_least and actual_rows < expected_rows)
   or (not at_least and actual_rows != expected_rows)
