{{ config(severity='error') }}

-- Expected row counts for the staging contract:
--   * La Liga has 20 clubs and 380 matches per season (20 clubs x 38 matchdays / 2).
--   * matches_history fetches the 3 prior seasons (HISTORICAL_SEASON_COUNT in
--     src/laliga_ingest/normalize/fdorg.py): 3 x 380 = 1140 rows, 3 seasons.
--   * scorers and dlt loads are variable in size, just must be non-empty.
with expected as (
    select
        20 as standings_rows,
        380 as matches_per_season,
        3 as historical_seasons
),

checks as (
    select
        'stg_fdorg__standings' as check_name,
        count(*) as actual_rows,
        (select standings_rows from expected) as expected_rows,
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
)

select *
from checks
where (at_least and actual_rows < expected_rows)
   or (not at_least and actual_rows != expected_rows)
