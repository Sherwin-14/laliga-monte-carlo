# La Liga Monte Carlo

A serverless dashboard that forecasts La Liga title and relegation probabilities,
alongside standings, top scorers, and betting analytics. Refreshed weekly (Tuesdays)
and served as a static site, $0 to run.

## Architecture

![](docs/architecture.png)

## Quick start

Prerequisites: `uv` (Python 3.13) and Node.js.

```bash
# install uv (manages Python 3.13 + project dependencies)
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/<your-username>/laliga-monte-carlo.git
cd laliga-monte-carlo

# set the two free API keys (football-data.org + PlayerElo) as secrets

make build   # installs Python + Node dependencies
make run     # ingest -> transform -> build Evidence sources
make dev     # local preview server
```

## Design Principles

- **Self-healing key resolution:** The football-data.org ↔ PlayerElo id mapping resolves itself at ingestion via each source's `?search=` endpoint. Because both APIs can turn a name into an id, cross-source keys re-discover themselves every Tuesday run, so a new top-five entrant or a changed id needs no manual edit. This source capability underpins the whole design and keeps the pipeline maintenance-free.

## Design Choices

Major architectural decisions that carry trade-offs or external constraints are documented in detail in the `docs/adr/` directory, while smaller implementation choices were made directly during development to keep the pipeline lean and maintainable.

### Minor Implementation Choices

- **Mechanism: Reload v/s Incremental:** Full reload every run truncates and rebuilds all tables from scratch. La Liga's data is tiny (a few hundred rows), so the usual reason for incremental loading doesn't apply.

- **Hosting: GitHub Pages v/s Vercel/Netlify:** Code, CI, and hosting stay in one place the Tuesday cron builds and publishes to Pages in a single workflow, with no second account or separate deploy pipeline. Pages is free for public repos and runs on GitHub's CDN-backed infrastructure, so uptime is a non-issue. Vercel/Netlify would add a second vendor for features (edge functions, preview deploys) this static dashboard doesn't need.

