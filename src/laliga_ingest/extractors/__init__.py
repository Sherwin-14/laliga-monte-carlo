"""Extraction layer: API clients and dlt resources, one module per source.

These modules own the side effects — HTTP, the DuckDB warehouse, the clock —
and glue the pure ``normalize`` helpers into dlt resources.
"""

from laliga_ingest.extractors import fdorg, playerelo
from laliga_ingest.extractors.base import make_pipeline

__all__ = ["fdorg", "make_pipeline", "playerelo"]
