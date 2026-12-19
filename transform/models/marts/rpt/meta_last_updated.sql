-- Operational metadata: one row with the latest successful dlt load time,
-- formatted for the dashboard footer. Not a fact: the warehouse is full-reload
-- and ephemeral, so no load history is kept.
select
    strftime(max(inserted_at) at time zone 'Asia/Kolkata', '%d %b %Y, %H:%M')
        || ' IST' as last_updated
from {{ ref('stg_dlt__loads') }}
where status = 0
