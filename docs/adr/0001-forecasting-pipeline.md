# 1. Forecasting Pipeline: In-House, Vendor, or Hybrid

Date: 2026-11-14
Status: Accepted

## Context

This project is inspired by the `matsonj/nba-monte-carlo` reference project, which forecasts NBA and NFL season outcomes. I am rethinking the whole dashboard that comes out of it, and my version aims to be leaner than the original. Title and relegation are the outcomes I forecast because they are the most straightforward to read in football. A title goes to the team that finishes first and relegation is decided by the final table, with no playoff bracket or series to model, which is what makes NBA and NFL seasons more complicated.

Producing these forecasts takes two components, and each one is a layer I would have to take care of. The first is a club strength rating: a number per club, such as an Elo rating, that can be turned into the probability of each match outcome. The second is a Monte Carlo simulation loop, which uses those probabilities to play out the remaining schedule. The reference project borrows its Elo ratings from FiveThirtyEight. The standings and probabilities are refreshed every Tuesday from the launch of the project, so both components have to run unattended on a weekly rhythm.

### Constraints

The project has three hard constraints. They are pass/fail filters, not trade-offs: an option that violates any one of them is rejected automatically, before any comparison on the criterion starts.

1. **Time to launch:** both layers must be ready within my dedicated timeframe (45 days).
2. **Availability:** any vendor I use must be reachable programmatically on a weekly schedule, without me circumventing its protections.
3. **Cost:** setup and future runs must cost me nothing. A free tier I stay inside qualifies; anything that charges per run — even a cent — does not.

### Criterion

Among the options that pass the constraints, one criterion decides:

- **Explainability:** whether I can understand the logic myself and explain it to someone else. This makes it easier to understand and validate the outputs.

## Decision

Use PlayerElo's La Liga simulation endpoint to source club Elo ratings, while building and running the Monte Carlo simulation in-house (**Option 5: Hybrid**).

Both PlayerElo's simulation output (Option 4) and the Hybrid satisfy the three constraints, so explainability decides. The club Elo input is undocumented in both approaches, but where Option 4 also treats the simulation itself as a black box, the Hybrid owns it, making the forecasting mechanics (how remaining fixtures are sampled and how final positions are counted) transparent.

## Consequences

### Benefits

- **Explainability:** I can explain the simulation layer, from match sampling to counting final table positions.
- **Control:** I decide the draw model, home advantage, and tie-breaker handling, and can tune them, though each introduces modelling assumptions I must validate (see Maintenance burden).
- **Cost is $0:** the weekly fetch to the simulation endpoint stays well inside the 500 requests/month free tier.

### Commitments

- **Attribution obligation:** PlayerElo data is under CC BY 4.0, so the dashboard must credit it and link to the licence.

### Trade-offs

- **Black-box inputs:** PlayerElo documents its player Elo methodology (a Davidson 3-way framework), but that drives the match probabilities, not the club Elo I consume, so I cannot defend the strength numbers.
- **Maintenance burden:** owning the simulation means its build, calibration, and ongoing validation of modelling assumptions are mine.

## Options Considered

Each option is checked against the constraints, then the survivors are assessed on explainability.

### 1. Full in-house build

Build both the strength rating and the simulation myself from scratch.

- **Constraints:** fails time to launch. The hard part is the rating layer: a reliable Elo system is not something you code once and ship — it has to be tuned on a long history of real results until its predictions track reality. Getting a rating that means the same thing across different clubs and different seasons takes specialised rating methodology. The data side is just as heavy: pulling in and cleaning enough history to calibrate against is a project of its own, one that adds new dependencies and more moving parts to maintain. The result is an open-ended research project rather than a bounded build, one that would consume my whole timeframe.

**Outcome:** rejected.

### 2. ClubElo

A long-running source of club Elo ratings only; it would still need an in-house simulation, as in Option 5.

- **Constraints:** fails availability. It sits behind Cloudflare bot protection, so it cannot be reached programmatically without circumventing it.

**Outcome:** rejected.

### 3. Vendor: Apify actor

A community actor that returns Monte Carlo title and relegation probabilities for La Liga directly.

- **Constraints:** fails cost. It is pay-per-event about $0.16 a La Liga run — and the constraint is that the pipeline costs nothing, not that it be cheap.

**Outcome:** rejected.

### 4. Vendor: PlayerElo

A live REST API with a dedicated La Liga simulation endpoint. I would use its probabilities as they come.

- **Constraints:** passes all three. Free tier of 500 requests/month, under a clear CC BY 4.0 licence.
- **Explainability:** low. Neither the club Elo derivation nor the simulation mechanics are documented, so the title probabilities are a black box.

**Outcome:** rejected. The Hybrid explains more of the pipeline.

### 5. Hybrid: PlayerElo ratings, in-house simulation

I take club Elo ratings from the same PlayerElo simulation endpoint and run my own simulation on them instead of using its probabilities.

- **Constraints:** passes all three. PlayerElo's free tier covers the weekly fetch under CC BY 4.0, while fixtures, results, and the current table come from the existing free `football-data.org` pipeline.
- **Explainability:** high on the simulation, which I write and control. The club Elo inputs remain undocumented.

**Outcome:** chosen.

## References

- [matsonj/nba-monte-carlo](https://github.com/matsonj/nba-monte-carlo): Reference project forecasting NBA and NFL outcomes.
- [FiveThirtyEight NBA Elo model](https://projects.fivethirtyeight.com/nba-model/nba_elo.csv): The live `nba_elo.csv` dataset and update formula that the reference project imports.
- [Apify Actor](https://apify.com/commodus67/football-soccer-monte-carlo-predictor/api/python): Community actor returning La Liga Monte Carlo probabilities.
- [ClubElo](https://clubelo.com/): Longest standing Elo provider.
- [PlayerElo API access](https://playerelo.football/api-access): La Liga simulation endpoint (`/v1/leagues/{id}/simulation`), used for club Elo ratings in the Hybrid approach.
- [football-data.org](https://www.football-data.org/): Free API providing fixtures, results, and standings.
- [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/): Licence covering PlayerElo data.
