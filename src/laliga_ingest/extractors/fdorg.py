"""Football-data.org ingestion: fixtures, standings, and top scorers."""

from collections.abc import Iterator
from datetime import date
from typing import Any

import dlt
from dlt.common.schema.typing import TColumnSchema

from laliga_ingest.extractors.base import make_pipeline
from laliga_ingest.http_client import fetch_json
from laliga_ingest.normalize.fdorg import (
    extract_matches,
    extract_scorers,
    extract_standings,
    historical_season_start_years,
)

FDORG_BASE_URL = "https://api.football-data.org/v4"
COMPETITION_CODE = "PD"
SCORERS_LIMIT = 500
MATCHES_LIMIT = 500
DATASET_NAME = "raw"

SCORER_COLUMNS: dict[str, TColumnSchema] = {
    "player_id": {"data_type": "bigint", "nullable": True},
    "player_name": {"data_type": "text", "nullable": True},
    "date_of_birth": {"data_type": "date", "nullable": True},
    "nationality": {"data_type": "text", "nullable": True},
    "team_id": {"data_type": "bigint", "nullable": True},
    "team_name": {"data_type": "text", "nullable": True},
    "goals": {"data_type": "bigint", "nullable": True},
    "assists": {"data_type": "bigint", "nullable": True},
    "penalties": {"data_type": "bigint", "nullable": True},
}

STANDINGS_COLUMNS: dict[str, TColumnSchema] = {
    "position": {"data_type": "bigint", "nullable": True},
    "team_id": {"data_type": "bigint", "nullable": True},
    "team_name": {"data_type": "text", "nullable": True},
    "team_crest": {"data_type": "text", "nullable": True},
    "played_games": {"data_type": "bigint", "nullable": True},
    "won": {"data_type": "bigint", "nullable": True},
    "draw": {"data_type": "bigint", "nullable": True},
    "lost": {"data_type": "bigint", "nullable": True},
    "points": {"data_type": "bigint", "nullable": True},
    "goals_for": {"data_type": "bigint", "nullable": True},
    "goals_against": {"data_type": "bigint", "nullable": True},
    "goal_difference": {"data_type": "bigint", "nullable": True},
}

MATCHES_COLUMNS: dict[str, TColumnSchema] = {
    "match_id": {"data_type": "bigint", "nullable": True},
    "season": {"data_type": "bigint", "nullable": True},
    "matchday": {"data_type": "bigint", "nullable": True},
    "utc_date": {"data_type": "text", "nullable": True},
    "status": {"data_type": "text", "nullable": True},
    "home_team_id": {"data_type": "bigint", "nullable": True},
    "home_team_name": {"data_type": "text", "nullable": True},
    "home_team_crest": {"data_type": "text", "nullable": True},
    "away_team_id": {"data_type": "bigint", "nullable": True},
    "away_team_name": {"data_type": "text", "nullable": True},
    "away_team_crest": {"data_type": "text", "nullable": True},
    "home_goals": {"data_type": "bigint", "nullable": True},
    "away_goals": {"data_type": "bigint", "nullable": True},
    "winner": {"data_type": "text", "nullable": True},
}


def _auth_header(api_key: str) -> dict[str, str]:
    """Return the football-data.org auth header for ``api_key``."""
    return {"X-Auth-Token": api_key}


def _fetch_matches(
    api_key: str, season: int | None = None
) -> list[dict[str, Any]]:
    """Fetch and flatten one season of La Liga matches from football-data.org.

    Args:
        api_key: The football-data.org key.
        season: The season's start year, or ``None`` for the current season.

    Returns:
        Flattened match rows (see ``normalize.fdorg.flatten_match``).
    """
    url = f"{FDORG_BASE_URL}/competitions/{COMPETITION_CODE}/matches"
    params: dict[str, Any] = {"limit": MATCHES_LIMIT}
    if season is not None:
        params["season"] = season
    data = fetch_json(url, headers=_auth_header(api_key), params=params)
    return extract_matches(data)


@dlt.resource(name="scorers", write_disposition="replace", columns=SCORER_COLUMNS)
def scorers(api_key: str) -> Iterator[dict[str, Any]]:
    """Yield flattened top-scorer rows for the current La Liga season."""
    url = f"{FDORG_BASE_URL}/competitions/{COMPETITION_CODE}/scorers"
    data = fetch_json(
        url, headers=_auth_header(api_key), params={"limit": SCORERS_LIMIT}
    )
    yield from extract_scorers(data)


@dlt.resource(name="standings", write_disposition="replace", columns=STANDINGS_COLUMNS)
def standings(api_key: str) -> Iterator[dict[str, Any]]:
    """Yield flattened table rows for the current La Liga season."""
    url = f"{FDORG_BASE_URL}/competitions/{COMPETITION_CODE}/standings"
    data = fetch_json(url, headers=_auth_header(api_key))
    yield from extract_standings(data)


@dlt.resource(name="matches", write_disposition="replace", columns=MATCHES_COLUMNS)
def matches(api_key: str) -> Iterator[dict[str, Any]]:
    """Yield flattened match rows for the current La Liga season."""
    yield from _fetch_matches(api_key)


@dlt.resource(
    name="matches_history", write_disposition="replace", columns=MATCHES_COLUMNS
)
def matches_history(api_key: str, today: date) -> Iterator[dict[str, Any]]:
    """Yield flattened match rows for past seasons, for head-to-head history."""
    for season in historical_season_start_years(today):
        yield from _fetch_matches(api_key, season)


def load_all(api_key: str, warehouse_path: str, today: date) -> None:
    """Fetch and load every football-data.org source into the shared warehouse.

    All four resources run in a single dlt pipeline call, so they load together
    as one job.

    Args:
        api_key: The football-data.org key.
        warehouse_path: Path to the DuckDB file shared with dbt.
        today: The date used to resolve which past seasons to fetch.
    """
    make_pipeline(warehouse_path, DATASET_NAME).run(
        [
            scorers(api_key),
            standings(api_key),
            matches(api_key),
            matches_history(api_key, today),
        ]
    )
