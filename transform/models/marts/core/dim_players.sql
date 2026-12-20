-- Player dimension: one row per player in the scorers list, keyed by the
-- deterministic md5 surrogate of football-data.org's player id. PlayerElo
-- enrichment (playerelo_player_id, position) is nullable; unresolved players
-- survive with football-data.org data only.
with scorers as (
    select * from {{ ref('stg_fdorg__scorers') }}
),

playerelo as (
    select * from {{ ref('stg_playerelo__players') }}
),

players as (
    select
        scorers.player_id as fdorg_player_id,
        playerelo.playerelo_player_id,
        scorers.player_name,
        playerelo.position,
        scorers.nationality,
        scorers.date_of_birth
    from scorers
    left join playerelo
        on scorers.player_id = playerelo.fdorg_player_id
),

as_of as (
    select cast('{{ var("run_date") }}' as date) as run_date
)

select
    {{ surrogate_key('players.fdorg_player_id') }} as player_key,
    players.fdorg_player_id,
    players.playerelo_player_id,
    case
        when players.playerelo_player_id is not null
            then 'https://media.api-sports.io/football/players/'
                || cast(players.playerelo_player_id as varchar) || '.png'
    end as player_image_url,
    players.player_name,
    players.position,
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
