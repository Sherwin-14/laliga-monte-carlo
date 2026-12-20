{{ config(severity='error') }}

-- Structural URL checks only (no network calls).
-- Expected formats:
--   * football-data.org team crest: https://crests.football-data.org/<id>.png
--   * API-Football team crest fallback: https://media.api-sports.io/football/teams/<id>.png
--   * API-Football player headshot: https://media.api-sports.io/football/players/<id>.png
with failures as (
    select
        'dim_teams.team_crest' as check_name,
        count(*) as failing_rows
    from {{ ref('dim_teams') }}
    where team_crest is not null
      and not (
          regexp_full_match(
              team_crest,
              '^https://crests\.football-data\.org/[0-9]+\.png$'
          )
          or regexp_full_match(
              team_crest,
              '^https://media\.api-sports\.io/football/teams/[0-9]+\.png$'
          )
      )

    union all

    select
        'dim_players.player_image_url',
        count(*)
    from {{ ref('dim_players') }}
    where (
        player_image_url is not null
        and not regexp_full_match(
            player_image_url,
            '^https://media\.api-sports\.io/football/players/[0-9]+\.png$'
        )
    )
    or (playerelo_player_id is not null and player_image_url is null)
    or (playerelo_player_id is null and player_image_url is not null)
)

select *
from failures
where failing_rows > 0
