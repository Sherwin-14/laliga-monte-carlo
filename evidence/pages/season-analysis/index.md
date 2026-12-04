---
title: Season Analysis
---

## The Pichichi Race

The Pichichi goes to La Liga's top scorer each season, an award given by the newspaper Marca and named after the Athletic Club striker Rafael "Pichichi" Moreno. Below are the current season's leading scorers by goals, refreshed every Tuesday.

```sql nationalities
select nationality
from (
    select 'All' as nationality, 0 as sort_order
    union all
    select distinct nationality, 1 as sort_order
    from src_rpt_scorers
    where nationality is not null
)
order by sort_order, nationality
```

```sql age_brackets
select age_bracket
from (
    select 'All' as age_bracket, 0 as sort_order
    union all
    select distinct age_bracket,
        case age_bracket
            when 'Under 21' then 1
            when '21-25' then 2
            when '26-30' then 3
            when '31+' then 4
            else 5
        end as sort_order
    from src_rpt_scorers
    where age_bracket is not null
)
order by sort_order
```

<Dropdown data={nationalities} name=nationality value=nationality title="Nationality" defaultValue={['All']}/>
<Dropdown data={age_brackets} name=age_bracket value=age_bracket title="Age Bracket" defaultValue={['All']}/>

```sql top_scorers
select * from src_rpt_scorers
where ('${inputs.nationality.value}' = 'All' or nationality = '${inputs.nationality.value}')
  and ('${inputs.age_bracket.value}' = 'All' or age_bracket = '${inputs.age_bracket.value}')
order by scorer_rank
```

<DataTable data={top_scorers} rows=10>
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
