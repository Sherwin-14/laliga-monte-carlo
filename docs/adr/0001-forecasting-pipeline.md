# 1. Forecasting Pipeline: In-House, Vendor, or Hybrid

Date: 2026-11-14
Status: Accepted

## Context

This project is inspired by the `matsonj/nba-monte-carlo` reference project, which forecasts NBA and NFL season outcomes. I am rethinking the whole dashboard that comes out of it, and my version aims to be leaner than the original. Title and relegation are the outcomes I forecast because they are the most straightforward to read in football. A title goes to the team that finishes first and relegation is decided by the final table, with no playoff bracket or series to model, which is what makes NBA and NFL seasons more complicated.

Producing these forecasts takes two components, and each one is a layer I would have to take care of. The first is a club strength rating: a number per club, such as an Elo rating, that can be turned into the probability of each match outcome. The second is a Monte Carlo simulation loop, which uses those probabilities to play out the remaining schedule. The reference project borrows its Elo ratings from FiveThirtyEight. The standings and probabilities are refreshed every Tuesday from the launch of the project, so both components have to run unattended on a weekly rhythm.

PlayerElo is also the required source for the dashboard's player-level features (player Elo, market value, playing style and transfer opportunities), so it cannot be swapped out of the product when choosing a forecast source. Because football-data.org and PlayerElo already require club and player identity reconciliation, adding another external provider for the forecast would add a third API, another mapping and another failure mode without removing PlayerElo. Keeping the source footprint at those two existing sources is therefore a premise of this decision, not a neutral outcome of the comparison.

Cost is not a constraint here, because the weekly forecast fetch is projected to run at $0 within PlayerElo's free tier.

### Constraints

The project has one hard constraint. It is a pass/fail filter, not a trade-off: an option that violates it is rejected automatically, before any comparison on the criterion starts.

1. **Time to launch:** both layers must be ready within my dedicated timeframe (45 days).

### Criterion

Among the options that pass the constraint, one criterion decides:

- **Explainability:** whether I can understand the logic myself and explain it to someone else. This makes it easier to understand and validate the outputs.

## Decision

Use PlayerElo's La Liga simulation endpoint to source club Elo ratings, while building and running the Monte Carlo simulation in-house (**Option 3: Hybrid**).

Both PlayerElo's simulation output (Option 2) and the Hybrid pass the time-to-launch constraint, so explainability decides. The club Elo input is undocumented in both approaches, but where Option 2 also treats the simulation itself as a black box, the Hybrid owns it, making the forecasting mechanics (how remaining fixtures are sampled and how final positions are counted) transparent.

## Consequences

### Benefits

- **Control:** I decide the draw model, home advantage, and tie-breaker handling.

### Commitments

- **Attribution obligation:** PlayerElo data is under CC BY 4.0, so the dashboard must credit it and link to the licence.

### Trade-offs

- **Black-box inputs:** PlayerElo documents its player Elo methodology (a Davidson 3-way framework), but that drives the match probabilities, not the club Elo I consume, so I cannot defend the strength numbers.
- **Maintenance burden:** owning the simulation means its build, calibration, testing, and ongoing backtesting are mine — but only for what I created. The club Elo inputs remain PlayerElo's.
- **Single-vendor concentration:** the forecast and the player-level features both depend on PlayerElo, so a change to its quota, endpoints or availability affects both.

## Options Considered

Each option is checked against the constraint, then the survivors are assessed on explainability.

### 1. Full in-house build

Build both the strength rating and the simulation myself from scratch.

- **Constraints:** fails time to launch. The hard part is the rating layer: a reliable Elo system is not something you code once and ship — it has to be tuned on a long history of real results until its predictions track reality. Getting a rating that means the same thing across different clubs and different seasons takes specialised rating methodology. The data side is just as heavy: pulling in and cleaning enough history to calibrate against is a project of its own, one that adds ingestion, calibration, and maintenance burden. The result is an open-ended research project rather than a bounded build, one that would consume my whole timeframe.

**Outcome:** rejected.

### 2. Vendor: PlayerElo

A live REST API with a dedicated La Liga simulation endpoint. I would use its probabilities as they come.

- **Constraints:** passes the time-to-launch constraint, under a clear CC BY 4.0 licence, with no additional provider or mapping.
- **Explainability:** low. Neither the club Elo derivation nor the simulation mechanics are documented, so the title probabilities are a black box.

**Outcome:** rejected. The Hybrid explains more of the pipeline.

### 3. Hybrid: PlayerElo ratings, in-house simulation

I take club Elo ratings from the same PlayerElo simulation endpoint and run my own simulation on them instead of using its probabilities.

- **Constraints:** passes the time-to-launch constraint. Fixtures, results, and the current table come from the existing `football-data.org` pipeline; no additional provider or mapping is introduced.
- **Explainability:** high on the simulation, which I write and control. The club Elo inputs remain undocumented.

**Outcome:** chosen.

## References

- [matsonj/nba-monte-carlo](https://github.com/matsonj/nba-monte-carlo): Reference project forecasting NBA and NFL outcomes.
- [PlayerElo API access](https://playerelo.football/api-access): La Liga simulation endpoint (`/v1/leagues/{id}/simulation`), used for club Elo ratings in the Hybrid approach.
- [football-data.org](https://www.football-data.org/): API providing fixtures, results, and standings.
- [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/): Licence covering PlayerElo data.
