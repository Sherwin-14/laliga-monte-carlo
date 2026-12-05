"""Shared dlt pipeline factory for the extractor modules."""

import dlt


def make_pipeline(warehouse_path: str, dataset_name: str) -> dlt.Pipeline:
    """Return the shared dlt pipeline writing to the raw DuckDB warehouse.

    Args:
        warehouse_path: Path to the DuckDB file shared with dbt.
        dataset_name: The dlt dataset (schema) to load into.

    Returns:
        A dlt pipeline configured for the DuckDB destination.
    """
    return dlt.pipeline(
        pipeline_name="laliga",
        destination=dlt.destinations.duckdb(credentials=warehouse_path),
        dataset_name=dataset_name,
    )
