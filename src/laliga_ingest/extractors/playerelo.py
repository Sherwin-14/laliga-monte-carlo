"""PlayerElo ingestion: value, playing style, and transfer opportunities for the
current season's top Pichichi scorers."""

import dlt
import duckdb

from laliga_ingest.extractors.base import make_pipeline
from laliga_ingest.http_client import fetch_json, throttle
from laliga_ingest.normalize.playerelo import (
    derive_search_token,
    extract_opportunities,
    extract_player_id,
    flatten_opportunity,
    flatten_player,
)

PLAYERELO_BASE_URL = "https://data-api.playerelo.football"
DATASET_NAME = "raw"
TOP_SCORERS_LIMIT = 20
MIN_SECONDS_BETWEEN_REQUESTS = 6.5  # 10 requests/min is one every 6s; add margin

PLAYER_COLUMNS = {
    "player_id": {"data_type": "text", "nullable": True},
    "player_name": {"data_type": "text", "nullable": True},
    "team_name": {"data_type": "text", "nullable": True},
    "goals": {"data_type": "bigint", "nullable": True},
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

OPPORTUNITY_COLUMNS = {
    "player_id": {"data_type": "text", "nullable": True},
    "player_name": {"data_type": "text", "nullable": True},
    "club_name": {"data_type": "text", "nullable": True},
    "score": {"data_type": "double", "nullable": True},
    "fit_score": {"data_type": "double", "nullable": True},
    "classification": {"data_type": "text", "nullable": True},
    "reason": {"data_type": "text", "nullable": True},
    "step": {"data_type": "double", "nullable": True},
}


def read_top_scorers(warehouse_path: str, limit: int) -> list[dict]:
    """Return the top ``limit`` scorers as ``{"name", "team", "goals"}`` rows.

    Reads the football-data.org raw scorers table, which must already be loaded.
    """
    db = duckdb.connect(warehouse_path, read_only=True)
    try:
        rows = db.execute(
            "select player_name, team_name, goals "
            "from raw.scorers order by goals desc limit ?",
            [limit],
        ).fetchall()
    finally:
        db.close()
    return [{"name": r[0], "team": r[1], "goals": r[2]} for r in rows]


def _auth_header(api_key: str) -> dict[str, str]:
    """Return the PlayerElo bearer auth header for ``api_key``."""
    return {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}


def _fetch(path: str, api_key: str, params: dict | None = None):
    """Throttled GET to the PlayerElo API, returning the parsed JSON."""
    throttle(MIN_SECONDS_BETWEEN_REQUESTS)
    return fetch_json(
        f"{PLAYERELO_BASE_URL}{path}",
        headers=_auth_header(api_key),
        params=params,
    )


@dlt.resource(
    name="playerelo_players", write_disposition="replace", columns=PLAYER_COLUMNS
)
def players(api_key: str, warehouse_path: str):
    """Yield flattened PlayerElo value + style rows for the top scorers.

    Each row carries a nested ``clubs`` list (one entry per destination club),
    which dlt normalises into a child table.
    """
    for scorer in read_top_scorers(warehouse_path, TOP_SCORERS_LIMIT):
        found = extract_player_id(
            _fetch(
                "/v1/players",
                api_key,
                {"search": derive_search_token(scorer["name"]), "limit": 1},
            )
        )
        if not found or found["id"] is None:
            continue
        value = _fetch(f"/v1/players/{found['id']}/value", api_key)
        style = _fetch(f"/v1/players/{found['id']}/style", api_key)
        opportunities = _fetch(f"/v1/players/{found['id']}/opportunities", api_key)
        row = flatten_player(scorer, found, value, style)
        row["clubs"] = [
            flatten_opportunity(found["id"], scorer["name"], club)
            for club in extract_opportunities(opportunities)
        ]
        yield row


def load_all(api_key: str, warehouse_path: str) -> None:
    """Fetch and load PlayerElo data into the shared warehouse.

    Args:
        api_key: The PlayerElo key.
        warehouse_path: Path to the DuckDB file shared with dbt (the
            football-data.org raw scorers table must already be loaded there).
    """
    make_pipeline(warehouse_path, DATASET_NAME).run([players(api_key, warehouse_path)])
