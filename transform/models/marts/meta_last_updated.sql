-- Single-row table: when the dashboard's data was last refreshed.
--
-- dlt stamps every successful load in its internal `raw._dlt_loads` table
-- (status = 0 means success). The most recent such stamp is the ingestion
-- time of the last refresh that completed. Because the dashboard only
-- rebuilds when every downstream step (dbt, evidence sources, static build)
-- also succeeds, this value only ever surfaces for a fully successful run.
--
-- Rendered in India Standard Time (Asia/Kolkata, UTC+5:30) for display.
select
    strftime(max(inserted_at) at time zone 'Asia/Kolkata', '%d %b %Y, %H:%M')
        || ' IST' as last_updated
from raw._dlt_loads
where status = 0
