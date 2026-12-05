"""La Liga data ingestion package.

Python's role in this repository is ingestion and glue code only: this package
fetches raw data from external sources (football-data.org, PlayerElo) and loads
it into the shared DuckDB warehouse for dbt to transform.

Layout:

* ``config`` / ``exceptions`` / ``http_client`` — shared constants, errors, and
  the HTTP helper (the shell's plumbing).
* ``normalize`` — pure parsing helpers (the functional core, no I/O).
* ``extractors`` — API clients and dlt resources, one module per source.
* ``pipeline`` — the orchestration entrypoint.
"""

__version__ = "0.1.0"
