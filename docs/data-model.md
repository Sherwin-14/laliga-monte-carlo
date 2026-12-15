# Data Model

The marts layer (`transform/models/marts/core`). Facts hold measures and foreign
keys only; dimensions hold descriptive attributes only. Everything joins on
in-house surrogate keys (`*_key`), never on source ids.

This file is the source of truth for the model — update the diagrams here whenever
the design changes.

## Conventions

| Marker | Meaning |
|---|---|
| `PK` | primary key — in-house surrogate, deterministic `md5()` of the natural key |
| `FK` | foreign key to a conformed dimension |
| `UK` | unique natural key — the source's own id |

## Overview — the star

Three conformed dimensions, four facts. `dim_teams` plays two roles (`team_key` =
current club, `club_key` = destination club).

```mermaid
erDiagram
    dim_players
    dim_teams
    dim_date
    fct_matches
    fct_standings
    fct_scorers
    fct_transfer_opportunities

    dim_teams ||--o{ fct_matches : "home_team_key"
    dim_teams ||--o{ fct_matches : "away_team_key"
    dim_date  ||--o{ fct_matches : "match_date_key"

    dim_teams ||--o| fct_standings : "team_key"

    dim_players ||--o| fct_scorers : "player_key"
    dim_teams   ||--o{ fct_scorers : "team_key"

    dim_players ||--o{ fct_transfer_opportunities : "player_key"
    dim_teams   ||--o{ fct_transfer_opportunities : "club_key"
```

## Subject area — Title & Relegation

```mermaid
erDiagram
    dim_teams {
        string team_key PK
        int fdorg_team_id UK
        int playerelo_team_id UK
        string team_name
        string team_crest
    }

    dim_date {
        int date_key PK
        date date
        int year
        int month
        int day
        string day_name
        boolean is_weekend
    }

    fct_matches {
        string match_key PK
        string home_team_key FK
        string away_team_key FK
        int match_date_key FK
        string season
        int matchday
        string status
        int home_goals
        int away_goals
        string winner
    }

    fct_standings {
        string team_key PK
        int position
        int played_games
        int won
        int draw
        int lost
        int points
        int goals_for
        int goals_against
        int goal_difference
    }

    dim_teams ||--o{ fct_matches : "home_team_key"
    dim_teams ||--o{ fct_matches : "away_team_key"
    dim_date  ||--o{ fct_matches : "match_date_key"
    dim_teams ||--o| fct_standings : "team_key"
```

## Subject area — Pichichi / Golden Boot

```mermaid
erDiagram
    dim_players {
        string player_key PK
        int fdorg_player_id UK
        int playerelo_player_id UK
        string player_name
        string position
        int age
        string nationality
        date date_of_birth
    }

    dim_teams {
        string team_key PK
        int fdorg_team_id UK
        int playerelo_team_id UK
        string team_name
    }

    fct_scorers {
        string player_key PK
        string team_key FK
        int goals
        int penalties
        float elo
        float market_value
    }

    fct_transfer_opportunities {
        string player_key PK
        string club_key PK
        float score
        float fit_score
        string affordability
        string classification
        string step
        string reason
        string band
    }

    dim_players ||--o| fct_scorers : "player_key"
    dim_teams   ||--o{ fct_scorers : "team_key"
    dim_players ||--o{ fct_transfer_opportunities : "player_key"
    dim_teams   ||--o{ fct_transfer_opportunities : "club_key"
```

## Notes

- **Conformed dimensions** — `dim_teams`, `dim_players` and `dim_date` each have
  one definition, shared by every fact that references them.
- **Role-playing** — `dim_teams.team_key` means *current club* on `fct_scorers`
  and *destination club* (as `club_key`) on `fct_transfer_opportunities`.
- **Surrogates** — `player_key`, `team_key`, `match_key` and `date_key` are
  deterministic `md5()` hashes of their natural key, generated identically in the
  dimension and every fact that references it (no join needed at build time).
- **No snapshot dates yet** — facts hold current state only. A `snapshot_date_key`
  is added back when the pipeline starts keeping history.
