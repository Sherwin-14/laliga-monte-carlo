select
    strftime(max(inserted_at) at time zone 'Asia/Kolkata', '%d %b %Y, %H:%M')
        || ' IST' as last_updated
from raw._dlt_loads
where status = 0
