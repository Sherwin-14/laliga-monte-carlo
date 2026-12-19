-- Player dimension: one row per player in the scorers list, keyed by the
-- deterministic md5 surrogate of football-data.org's player id. Holds the
-- descriptive attributes (including date of birth and age as of the run
-- date); scoring measures live in fct_scorers.
with players as (
    select distinct
        player_id as fdorg_player_id,
        player_name,
        nationality,
        date_of_birth
    from {{ ref('stg_fdorg__scorers') }}
),

as_of as (
    select cast('{{ var("run_date") }}' as date) as run_date
)

select
    {{ surrogate_key('players.fdorg_player_id') }} as player_key,
    players.fdorg_player_id,
    players.player_name,
    players.nationality,
    players.date_of_birth,
    -- Whole-year age as of the run date, birthday-aware (not a naive year difference).
    extract(year from as_of.run_date) - extract(year from players.date_of_birth)
        - case
            when extract(month from as_of.run_date) < extract(month from players.date_of_birth)
              or (
                extract(month from as_of.run_date) = extract(month from players.date_of_birth)
                and extract(day from as_of.run_date) < extract(day from players.date_of_birth)
              )
            then 1
            else 0
          end as age
from players
cross join as_of
order by players.player_name
