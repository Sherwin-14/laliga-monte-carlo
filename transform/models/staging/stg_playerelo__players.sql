with source as (
    select * from {{ source('playerelo', 'players') }}
),

renamed as (
    select
        cast(fdorg_player_id as bigint) as fdorg_player_id,
        cast(fdorg_team_id as bigint) as fdorg_team_id,
        cast(fdorg_player_name as varchar) as fdorg_player_name,
        cast(fdorg_team_name as varchar) as fdorg_team_name,
        cast(goals as bigint) as goals,
        cast(playerelo_player_id as bigint) as playerelo_player_id,
        cast(playerelo_player_name as varchar) as playerelo_player_name,
        cast(playerelo_team as varchar) as playerelo_team,
        cast(playerelo_league as varchar) as playerelo_league,
        cast(elo as double) as elo,
        cast(estimated_value as bigint) as estimated_value,
        cast(age as bigint) as age,
        cast(position as varchar) as position,
        cast(style_label as varchar) as style_label,
        cast(style_pos as varchar) as style_pos,
        cast(style_possession as double) as style_possession,
        cast(style_chance_creation as double) as style_chance_creation,
        cast(style_attacking as double) as style_attacking,
        cast(style_dribbling as double) as style_dribbling,
        cast(style_pressing_duels as double) as style_pressing_duels,
        cast(style_discipline as double) as style_discipline
    from source
)

select * from renamed
