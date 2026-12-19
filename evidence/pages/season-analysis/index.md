---
title: Season Analysis
---

## The Pichichi Race

The Pichichi goes to La Liga's top scorer each season, an award given by the newspaper Marca and named after the Athletic Club striker Rafael "Pichichi" Moreno. Below are the current season's top five scorers, refreshed every Tuesday.

```sql top_scorers
select * from src_rpt_scorers
order by scorer_rank
limit 5
```

<DataTable data={top_scorers}>
  <Column id=scorer_rank title="#"/>
  <Column id=player_name title="Player"/>
  <Column id=team_name title="Team"/>
  <Column id=nationality title="Nationality"/>
  <Column id=age title="Age"/>
  <Column id=goals title="Goals"/>
  <Column id=penalties title="Penalties"/>
</DataTable>
