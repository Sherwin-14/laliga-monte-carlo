with source as (
    select * from {{ source('dlt', '_dlt_loads') }}
),

renamed as (
    select
        cast(load_id as varchar) as load_id,
        cast(schema_name as varchar) as schema_name,
        cast(status as bigint) as status,
        cast(inserted_at as timestamptz) as inserted_at
    from source
)

select * from renamed
