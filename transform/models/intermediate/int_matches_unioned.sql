-- Full match history: the current season's fixtures stacked with the three
-- prior seasons. `UNION ALL BY NAME` matches columns by name, not position, so
-- a reordered column in either staging model can't silently misalign the data.
select * from {{ ref('stg_fdorg__matches') }}
union all by name
select * from {{ ref('stg_fdorg__matches_history') }}
