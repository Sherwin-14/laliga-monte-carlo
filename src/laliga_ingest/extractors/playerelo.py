"""PlayerElo ingestion: club Team Elo, value, playing style, and transfer
opportunities for the current season's top Pichichi scorers."""

import csv
import logging
from collections.abc import Iterator
from typing import Any

import dlt
import duckdb
from dlt.common.schema.typing import TColumnSchema

from laliga_ingest.extractors.base import make_pipeline
from laliga_ingest.http_client import fetch_json, throttle
from laliga_ingest.normalize.playerelo import (
    derive_search_token,
    extract_opportunities,
    extract_opportunity_context,
    extract_player_candidates,
    flatten_club,
    flatten_opportunity,
    flatten_player,
    parse_team_mapping_rows,
    resolve_player,
    resolve_team_mapping,
)

LOGGER = logging.getLogger(__name__)

PLAYERELO_BASE_URL = "https://data-api.playerelo.football"
DATASET_NAME = "raw"
TOP_SCORERS_LIMIT = 5
PLAYER_SEARCH_LIMIT = 20
MIN_SECONDS_BETWEEN_REQUESTS = 6.5

CLUB_COLUMNS: dict[str, TColumnSchema] = {
    "playerelo_team_id": {"data_type": "bigint", "nullable": True},
    "playerelo_club_name": {"data_type": "text", "nullable": True},
    "team_elo": {"data_type": "double", "nullable": True},
    "league_name": {"data_type": "text", "nullable": True},
    "last_played": {"data_type": "text", "nullable": True},
}

PLAYER_COLUMNS: dict[str, TColumnSchema] = {
    "fdorg_player_id": {"data_type": "bigint", "nullable": True},
    "fdorg_team_id": {"data_type": "bigint", "nullable": True},
    "fdorg_player_name": {"data_type": "text", "nullable": True},
    "fdorg_team_name": {"data_type": "text", "nullable": True},
    "goals": {"data_type": "bigint", "nullable": True},
    "playerelo_player_id": {"data_type": "text", "nullable": True},
    "playerelo_player_name": {"data_type": "text", "nullable": True},
    "playerelo_team": {"data_type": "text", "nullable": True},
    "playerelo_league": {"data_type": "text", "nullable": True},
    "elo": {"data_type": "double", "nullable": True},
    "estimated_value": {"data_type": "bigint", "nullable": True},
    "age": {"data_type": "bigint", "nullable": True},
    "position": {"data_type": "text", "nullable": True},
    "style_label": {"data_type": "text", "nullable": True},
    "style_pos": {"data_type": "text", "nullable": True},
    "style_possession": {"data_type": "double", "nullable": True},
    "style_chance_creation": {"data_type": "double", "nullable": True},
    "style_attacking": {"data_type": "double", "nullable": True},
    "style_dribbling": {"data_type": "double", "nullable": True},
    "style_pressing_duels": {"data_type": "double", "nullable": True},
    "style_discipline": {"data_type": "double", "nullable": True},
}

def read_team_mapping(seed_path: str) -> list[dict[str, Any]]:
    """Read and validate the human-verified team mapping seed.

    Args:
        seed_path: Path to ``seed_team_mapping.csv``.

    Returns:
        Parsed mapping rows with integer football-data.org and PlayerElo ids.

    Raises:
        OSError: If the seed file cannot be read.
        ValidationError: If the seed rows are malformed.
    """
    with open(seed_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return parse_team_mapping_rows(rows)


def read_top_scorers(warehouse_path: str, limit: int) -> list[dict[str, Any]]:
    """Return the top ``limit`` scorers from the football-data.org raw table.

    Args:
        warehouse_path: Path to the DuckDB warehouse.
        limit: Maximum number of scorers to return.

    Returns:
        Scorer dicts with football-data.org player/team ids, names and goals.

    Raises:
        duckdb.Error: If the warehouse or ``raw.scorers`` cannot be queried.
    """
    db = duckdb.connect(warehouse_path, read_only=True)
    try:
        rows = db.execute(
            "select player_id, player_name, team_id, team_name, goals "
            "from raw.scorers order by goals desc, player_name asc limit ?",
            [limit],
        ).fetchall()
    finally:
        db.close()
    return [
        {
            "player_id": row[0],
            "name": row[1],
            "team_id": row[2],
            "team": row[3],
            "goals": row[4],
        }
        for row in rows
    ]


def _auth_header(api_key: str) -> dict[str, str]:
    """Return the PlayerElo bearer auth header for ``api_key``.

    Args:
        api_key: The PlayerElo API key.

    Returns:
        Headers carrying bearer auth and JSON accept.
    """
    return {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}


def _fetch(
    path: str, api_key: str, params: dict[str, Any] | None = None
) -> Any:
    """Throttled GET to the PlayerElo API, returning the parsed JSON.

    Args:
        path: Endpoint path beginning with ``/v1/...``.
        api_key: The PlayerElo API key.
        params: Optional query-string parameters.

    Returns:
        The parsed JSON response.
    """
    throttle(MIN_SECONDS_BETWEEN_REQUESTS)
    return fetch_json(
        f"{PLAYERELO_BASE_URL}{path}",
        headers=_auth_header(api_key),
        params=params,
    )


def _log_verified_player(
    scorer: dict[str, Any], candidate: dict[str, Any]
) -> None:
    """Log one successful player resolution at the API boundary.

    Args:
        scorer: Scorer row from football-data.org.
        candidate: Verified PlayerElo candidate.
    """
    LOGGER.info(
        "Resolved %s to PlayerElo id %s (%s)",
        scorer["name"],
        candidate["id"],
        candidate["team"],
    )


def _search_verified_player(
    api_key: str, scorer: dict[str, Any], expected_team_name: str
) -> dict[str, Any] | None:
    """Search PlayerElo and return the verified candidate, if any.

    Args:
        api_key: The PlayerElo API key.
        scorer: Scorer row from football-data.org.
        expected_team_name: Mapped PlayerElo club name from the seed.

    Returns:
        The verified candidate, or ``None`` when no unique match exists.
    """
    payload = _fetch(
        "/v1/players",
        api_key,
        {"search": derive_search_token(scorer["name"]), "limit": PLAYER_SEARCH_LIMIT},
    )
    candidates = extract_player_candidates(payload)
    candidate = resolve_player(scorer, candidates, expected_team_name)
    if candidate is None:
        LOGGER.warning(
            "Skipping unverified PlayerElo match for %s (%s)",
            scorer["name"],
            scorer["team"],
        )
        return None
    _log_verified_player(scorer, candidate)
    return candidate


def _find_verified_player(
    api_key: str, scorer: dict[str, Any], team_mapping: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Find the single verified PlayerElo candidate for one scorer.

    Args:
        api_key: The PlayerElo API key.
        scorer: Scorer row from football-data.org.
        team_mapping: Parsed team mapping seed rows.

    Returns:
        The verified candidate, or ``None`` when unmapped or unverified.
    """
    mapping = resolve_team_mapping(team_mapping, scorer["team_id"])
    if mapping is None:
        LOGGER.warning(
            "Skipping PlayerElo lookup for %s: fdorg team %s not in seed",
            scorer["name"],
            scorer["team_id"],
        )
        return None
    return _search_verified_player(
        api_key, scorer, mapping["playerelo_team_name"]
    )


@dlt.resource(
    name="playerelo_clubs", write_disposition="replace", columns=CLUB_COLUMNS
)
def clubs(
    api_key: str, team_mapping: list[dict[str, Any]]
) -> Iterator[dict[str, Any]]:
    """Yield Team Elo rows for every mapped La Liga club.

    Args:
        api_key: The PlayerElo API key.
        team_mapping: Parsed team mapping seed rows.

    Yields:
        Flattened club Team Elo rows.
    """
    for mapping in team_mapping:
        team_id = mapping["playerelo_team_id"]
        payload = _fetch(f"/v1/clubs/{team_id}", api_key)
        yield flatten_club(mapping, payload)


def _flatten_opportunities(
    found: dict[str, Any],
    scorer: dict[str, Any],
    payload: dict[str, Any],
) -> list[dict[str, Any]]:
    """Flatten all destination clubs for one opportunities response.

    Args:
        found: Verified PlayerElo player-search candidate.
        scorer: Scorer row from football-data.org.
        payload: Parsed opportunities response.

    Returns:
        Flat destination-club rows carrying player/meta context.
    """
    context = extract_opportunity_context(payload)
    return [
        flatten_opportunity(found, scorer, club, context)
        for club in extract_opportunities(payload)
    ]


@dlt.resource(
    name="playerelo_players", write_disposition="replace", columns=PLAYER_COLUMNS
)
def players(
    api_key: str, warehouse_path: str, team_mapping: list[dict[str, Any]]
) -> Iterator[dict[str, Any]]:
    """Yield flattened PlayerElo value + style rows for the top scorers.

    Each row carries a nested ``clubs`` list (one entry per destination club),
    which dlt normalises into a child table.

    Args:
        api_key: The PlayerElo API key.
        warehouse_path: Path to the DuckDB warehouse containing raw scorers.
        team_mapping: Parsed team mapping seed rows.

    Yields:
        Flattened enriched player rows with nested opportunities.
    """
    for scorer in read_top_scorers(warehouse_path, TOP_SCORERS_LIMIT):
        found = _find_verified_player(api_key, scorer, team_mapping)
        if found is None:
            continue
        value = _fetch(f"/v1/players/{found['id']}/value", api_key)
        style = _fetch(f"/v1/players/{found['id']}/style", api_key)
        opportunities = _fetch(
            f"/v1/players/{found['id']}/opportunities", api_key
        )
        row = flatten_player(scorer, found, value, style)
        row["clubs"] = _flatten_opportunities(found, scorer, opportunities)
        yield row


def load_all(api_key: str, warehouse_path: str, team_mapping_path: str) -> None:
    """Fetch and load PlayerElo data into the shared warehouse.

    Args:
        api_key: The PlayerElo key.
        warehouse_path: Path to the DuckDB file shared with dbt (the
            football-data.org raw scorers table must already be loaded there).
        team_mapping_path: Path to the human-verified team mapping seed.
    """
    team_mapping = read_team_mapping(team_mapping_path)
    make_pipeline(warehouse_path, DATASET_NAME).run(
        [
            clubs(api_key, team_mapping),
            players(api_key, warehouse_path, team_mapping),
        ]
    )
