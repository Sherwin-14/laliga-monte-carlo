"""Ingestion entrypoint: load the external sources into the shared DuckDB
warehouse."""

from datetime import date

import dlt

from laliga_ingest.config import FDORG_API_KEY_PATH, WAREHOUSE_PATH
from laliga_ingest.exceptions import ConfigError
from laliga_ingest.extractors.fdorg import load_all


def read_fdorg_api_key() -> str:
    """Return the football-data.org key from dlt's secrets.

    Returns:
        The API key string.

    Raises:
        ConfigError: If the key is not set in ``src/.dlt/secrets.toml``.
    """
    key = dlt.secrets.get(FDORG_API_KEY_PATH)
    if not key:
        raise ConfigError(f"{FDORG_API_KEY_PATH} is not set in src/.dlt/secrets.toml")
    return key


def main() -> None:
    """Run the current-season ingestion steps."""
    api_key = read_fdorg_api_key()
    today = date.today()
    load_all(api_key, WAREHOUSE_PATH, today)


if __name__ == "__main__":
    main()
