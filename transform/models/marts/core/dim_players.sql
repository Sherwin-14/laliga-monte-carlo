-- Player dimension: one row per player in the scorers list, keyed by
-- football-data.org's player id. Holds the descriptive attributes (including
-- date of birth for age); scoring measures live in fct_scorers.
select distinct
    player_id,
    player_name,
    nationality,
    date_of_birth
from {{ ref('stg_fdorg__scorers') }}
order by player_name
