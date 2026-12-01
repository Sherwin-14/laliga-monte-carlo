---
title: Season Analysis
---

## The Pichichi Race

The Pichichi goes to La Liga's top scorer each season, an award given by the newspaper Marca and named after the Athletic Club striker Rafael "Pichichi" Moreno. Below are the current season's leading scorers by goals, refreshed every Tuesday.

```sql top_scorers
select * from src_fct_top_scorers
order by scorer_rank
```

<DataTable data={top_scorers} rows=5>
  <Column id=scorer_rank title="#"/>
  <Column id=player_name title="Player"/>
  <Column id=team_name title="Team"/>
  <Column id=nationality title="Nationality"/>
  <Column id=age title="Age"/>
  <Column id=goals title="Goals"/>
  <Column id=penalties title="Penalties"/>
</DataTable>

```sql last_updated
select last_updated from src_last_updated
```

<div class="last-updated">
    Data update time: <Value data={last_updated} column=last_updated />
</div>
