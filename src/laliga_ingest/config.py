"""Shared configuration constants for the ingestion layer.

Everything that would otherwise be a magic string or number lives here.
Source-specific constants (base URLs, column schemas, limits) stay in their own
module under ``extractors/``.
"""

WAREHOUSE_PATH = "../data/warehouse/laliga.duckdb"
TEAM_MAPPING_PATH = "../transform/seeds/seed_team_mapping.csv"

# dlt secrets TOML paths (``.dlt/secrets.toml``), namespaced by extractor.
FDORG_API_KEY_PATH = "extractors.fdorg.api_key"
PLAYERELO_API_KEY_PATH = "extractors.playerelo.api_key"
