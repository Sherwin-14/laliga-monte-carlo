-- Conformed team dimension: all clubs referenced by any fact.
-- * football-data.org La Liga clubs keep fdorg identity/name/crest; the seed
--   attaches their PlayerElo team id for the La Liga crosswalk.
-- * PlayerElo-only destination clubs get a namespaced surrogate key and use
--   the PlayerElo club name plus the public API-Football crest URL fallback.
with teams as (
    select home_team_id as fdorg_team_id, home_team_name as team_name, home_team_crest as team_crest
    from {{ ref('int_matches_unioned') }}

    union by name

    select away_team_id as fdorg_team_id, away_team_name as team_name, away_team_crest as team_crest
    from {{ ref('int_matches_unioned') }}
),

deduped as (
    select
        fdorg_team_id,
        team_name,
        team_crest,
        row_number() over (
            partition by fdorg_team_id
            order by team_name nulls last, team_crest nulls last
        ) as row_num
    from teams
    where fdorg_team_id is not null
),

mapped_fdorg_teams as (
    select
        deduped.fdorg_team_id,
        mapping.playerelo_team_id,
        deduped.team_name as team_name,
        deduped.team_crest as team_crest,
        null::varchar as playerelo_club_name
    from deduped
    left join {{ ref('seed_team_mapping') }} as mapping
        on deduped.fdorg_team_id = mapping.fdorg_team_id
    where deduped.row_num = 1
),

playerelo_destination_clubs as (
    select
        opportunities.playerelo_team_id,
        opportunities.club_name as playerelo_club_name,
        row_number() over (
            partition by opportunities.playerelo_team_id
            order by opportunities.club_name nulls last
        ) as row_num
    from {{ ref('stg_playerelo__opportunities') }} as opportunities
    left join {{ ref('seed_team_mapping') }} as mapping
        on opportunities.playerelo_team_id = mapping.playerelo_team_id
    where opportunities.playerelo_team_id is not null
      and mapping.playerelo_team_id is null
),

playerelo_only_teams as (
    select
        null::bigint as fdorg_team_id,
        playerelo_team_id,
        null::varchar as team_name,
        null::varchar as team_crest,
        playerelo_club_name
    from playerelo_destination_clubs
    where row_num = 1
),

unioned as (
    select * from mapped_fdorg_teams
    union all
    select * from playerelo_only_teams
)

select
    case
        when fdorg_team_id is not null
            then {{ surrogate_key('fdorg_team_id') }}
        else md5('playerelo:' || cast(playerelo_team_id as varchar))
    end as team_key,
    fdorg_team_id,
    playerelo_team_id,
    coalesce(team_name, playerelo_club_name) as team_name,
    case
        when team_crest is not null then team_crest
        when playerelo_team_id is not null
            then 'https://media.api-sports.io/football/teams/'
                || cast(playerelo_team_id as varchar) || '.png'
        else null
    end as team_crest
from unioned
order by team_name
