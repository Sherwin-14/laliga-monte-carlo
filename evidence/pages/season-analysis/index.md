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
  <Column id=elo title="Elo" fmt=num0/>
  <Column id=market_value title="Value (€M)" fmt=num1/>
</DataTable>

## Transfer Opportunities

Transfer recommendations for the current top five scorers, ranked by opportunity score. Opportunities with insufficient squad data are excluded.

```sql transfer_players
select player_name
from src_rpt_scorers
order by scorer_rank
limit 5
```

<Dropdown data={transfer_players} name=player_name value=player_name title="Player" defaultValue={['Raphinha']}/>

```sql transfer_opportunities
select
    club_crest,
    club_name,
    score,
    reason,
    '?player_key=' || player_key || '&club_key=' || club_key as detail_url
from src_rpt_transfer_opportunities
where player_name = '${inputs.player_name.value}'
  and coalesce(reason, '') <> 'insufficient data'
order by score desc, club_name asc
limit 10
```

<DataTable data={transfer_opportunities} link="detail_url" rows=10>
  <Column id=club_crest contentType=image height=25px title=" "/>
  <Column id=club_name title="Club"/>
  <Column id=score title="Score"/>
  <Column id=reason title="Why"/>
</DataTable>

Click a club row to open the full analysis behind the recommendation.

<TransferDetail />
