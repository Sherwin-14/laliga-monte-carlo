with source as (
    select * from {{ source('playerelo', 'clubs') }}
),

renamed as (
    select
        cast(playerelo_team_id as bigint) as playerelo_team_id,
        cast(playerelo_club_name as varchar) as playerelo_club_name,
        cast(team_elo as double) as team_elo,
        cast(league_name as varchar) as league_name,
        cast(last_played as date) as last_played
    from source
)

select * from renamed
