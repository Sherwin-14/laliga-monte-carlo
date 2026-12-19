"""Ingestion entrypoint: load the external sources into the shared DuckDB
warehouse."""

from datetime import date

import dlt

from laliga_ingest.config import (
    FDORG_API_KEY_PATH,
    PLAYERELO_API_KEY_PATH,
    TEAM_MAPPING_PATH,
    WAREHOUSE_PATH,
)
from laliga_ingest.exceptions import ConfigError
from laliga_ingest.extractors.fdorg import load_all as load_fdorg
from laliga_ingest.extractors.playerelo import load_all as load_playerelo


def read_api_key(secret_path: str, source_name: str) -> str:
    """Return an API key from dlt's secrets, failing when it is missing.

    Args:
        secret_path: dlt secrets path (e.g. ``extractors.fdorg.api_key``).
        source_name: Human-readable source name for the error message.

    Returns:
        The API key string.

    Raises:
        ConfigError: If the key is not set in ``src/.dlt/secrets.toml``.
    """
    key = dlt.secrets.get(secret_path)
    if not key:
        raise ConfigError(f"{secret_path} ({source_name}) is not set in src/.dlt/secrets.toml")
    return key


def main() -> None:
    """Run the current-season ingestion steps for both sources."""
    fdorg_api_key = read_api_key(FDORG_API_KEY_PATH, "football-data.org")
    playerelo_api_key = read_api_key(PLAYERELO_API_KEY_PATH, "PlayerElo")
    load_fdorg(fdorg_api_key, WAREHOUSE_PATH, date.today())
    load_playerelo(playerelo_api_key, WAREHOUSE_PATH, TEAM_MAPPING_PATH)


if __name__ == "__main__":
    main()
