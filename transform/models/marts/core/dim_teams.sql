with teams as (
    select home_team_id as team_id, home_team_name as team_name, home_team_crest as team_crest
    from {{ ref('int_matches_unioned') }}

    union by name

    select away_team_id as team_id, away_team_name as team_name, away_team_crest as team_crest
    from {{ ref('int_matches_unioned') }}
),

deduped as (
    select
        team_id,
        team_name,
        team_crest,
        row_number() over (
            partition by team_id
            order by team_name nulls last, team_crest nulls last
        ) as row_num
    from teams
    where team_id is not null
)

select
    team_id,
    team_name,
    team_crest
from deduped
where row_num = 1
order by team_name
