# AGENTS.md

Guidance for AI coding agents working in this repository. Read it fully before making changes.

## Project

A public dashboard forecasting La Liga title and relegation probabilities, refreshed weekly (Tuesdays) by a GitHub Actions job.

- **Sources:** fixtures and standings from football-data.org (via dlt) and team Elo ratings from PlayerElo's La Liga simulation endpoint (via dlt).
- **Warehouse and transformation:** DuckDB and dbt. The Monte Carlo simulation is written in dbt (SQL), not in Python.
- **Python's role:** ingestion and glue code only.
- **BI layer:** Evidence (evidence.dev), built and deployed from GitHub.

See `docs/adr/` for recorded architecture decisions. Read the relevant ADR before proposing changes to architecture.

## Non-negotiable rules

1. **Write strictly functional Python, never OOP.** Functions and immutable data only; no classes or stateful objects. Details in "Functional Python".
2. **Use uv and Ruff.** Manage the environment and run all project tools (ruff, pytest, dbt) through uv. Run Ruff whenever I ask.
3. **Meet the "Code rules" below.** A change that breaks them is not done.

If a request conflicts with these rules, say so and ask before proceeding.

## Pipeline Best Practices

- **Keep layers focused:** Python (`dlt`) handles ingestion and boundary validation; `dbt` (DuckDB SQL) runs transformations, tie-breakers, and the Monte Carlo simulation; Evidence (`evidence.dev`) renders BI views from marts without embedding business logic.
- **Make weekly runs idempotent:** Design Tuesday refreshes so re-running a job does not duplicate fixtures, standings, or ratings, and never run `dlt` and `dbt` concurrently against the same DuckDB database.
- **Schema drift must never fail the pipeline:** Ingestion is tolerant — missing or null source fields become `None`, and the dlt schema is declared explicitly (the `columns=` hint) so every column still materializes — and cosmetic data-quality checks run as non-blocking warnings surfaced at the end of the run. This tolerance covers column drift only; malformed responses, HTTP errors and failed grain, key or row-count tests still fail fast.
- **Keep simulations deterministic:** Pass `seed`, `num_simulations`, and `run_date` via `dbt` variables rather than reading the system clock inside SQL models.
- **Honor source commitments:** Keep PlayerElo CC BY 4.0 attribution visible on the dashboard as required by `docs/adr/004-monte-carlo-simulation.md`.

## Functional Python

- **No classes with behavior:** no methods, `self`, inheritance, mixins, abstract base classes, or patterns that depend on them.
- **Allowed exceptions:** immutable data records (`@dataclass(frozen=True)`, `NamedTuple`, `TypedDict`) with no methods and no inheritance, custom exception types, and classes a library forces on us. Ask if unsure.
- **Pure functions by default.** Output depends only on arguments, and nothing outside the function changes.
- **Do not mutate arguments or shared structures.** Return new values.
- **No global mutable state.** Constants are fine, in `UPPER_CASE`.
- **Functional core, imperative shell.** Pure logic (parsing, validating, normalizing, reshaping) is separate from side effects (HTTP, database, files, logging, the clock). Side effects live in a thin outer layer.
- **Pass dependencies as arguments:** the current date, the HTTP client, the DB connection.
- **Prefer comprehensions, `map`, `filter`, `functools` and `itertools`** over loops that fill a mutable accumulator.

## Code rules

- **Function size:** at most 20 lines, not counting the docstring, and one job each, named with a verb. If a block needs a comment to explain it, extract it into a named function instead.
- **Types and docs:** type hints on every function, including the return type. Google-style docstrings on every function, with `Args`, `Returns` and `Raises` sections where they apply. No module-level docstrings.
- **Control flow:** guard clauses and early returns. No more than two levels of nesting.
- **Errors:**
  - Validate at the boundary (API responses, database rows, config).
  - Raise a specific exception from the project's exceptions module (for example `FetchError`). The message states what was wrong, what was expected and what was received, plus context (endpoint, team, matchday, run date).
  - Use `raise ... from err` to keep the cause.
  - No bare `except:`, no swallowed exceptions, and no `None` or default returned to hide a failure. The one exception is column-drift tolerance (see Pipeline Best Practices).
- **Logging:** use the `logging` module with structured messages, only at the boundaries and never inside pure functions. No `print`. Never log API keys or other secrets.
- **Constants:** no magic numbers or strings. Define each as a named `UPPER_CASE` constant once and import it.
- **Readability:** assign intermediate results to named variables. No more than two chained calls in one expression, and no comprehension nested more than one level.
- **No metaprogramming or monkey-patching.** Decorators only where a library requires them (for example dlt).
- **No commented-out or dead code.** Git remembers.

## Data modelling

Follow Kimball dimensional modelling best practices.

- Declare the grain of every fact table in one sentence before building it, and never mix grains in one table.
- Keep facts (measures and keys) separate from dimensions (descriptive attributes). Facts hold dimension keys, not names.
- Use conformed dimensions: one definition of each entity (such as a team), shared by every fact.
- Test the keys: `unique` and `not_null` on each table's grain, and `relationships` from fact keys to dimensions.
- Report models read the facts and dimensions. They do not redefine business rules.

## dbt

- **Layers and names:**
  - `staging`: `stg_<source>__<table>`, views, cast and rename only, no joins and no business logic. Only staging models use `source()`.
  - `intermediate`: `int_<name>`, only for a step that two or more models need.
  - `marts/core`: `dim_<entity>` and `fct_<process>`. `marts/rpt`: `rpt_<page_section>`.
- **Dependency direction:** `rpt` models `ref()` only core models. Core models `ref()` intermediate or staging models. Nothing references a later layer.
- **SQL style:** import CTEs at the top, one named CTE per step, and a final `select`.
- **Reproducible runs:** the simulation takes its seed and number of simulations as variables, and the run date is passed in, never read from the clock inside a model.

## Testing

- Write `pytest` tests for every new pure function, including edge cases (malformed API response, missing field, duplicate fixture, empty result).
- Do not call real external APIs in tests. Pass in fixture data instead.

## Workflow

1. Read the relevant code and ADRs before editing.
2. Make the smallest change that solves the task. Do not edit files unrelated to it; if you notice an unrelated problem, list it in your summary instead of fixing it.
3. Keep each change to one logical purpose. Before calling it done, run `pytest` for any Python you touched and `uv run dbt build --select <changed models>+` for any models you touched. Run Ruff when I ask, until it is clean.
4. In your summary, state what changed and the Ruff, test and dbt results for any run you did.

## When unsure

Ask, rather than guess. In particular, ask before adding a dependency, introducing a class, disabling a lint rule, or changing an architecture decision recorded in `docs/adr/`.