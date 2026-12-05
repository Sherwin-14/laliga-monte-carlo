"""Shared HTTP helpers for the ingestion layer."""

import time
from typing import Any

from dlt.sources.helpers import requests

from laliga_ingest.exceptions import FetchError


def fetch_json(
    url: str,
    headers: dict | None = None,
    params: dict | None = None,
) -> Any:
    """Return the parsed JSON body from a GET request, failing fast on errors.

    Args:
        url: The full request URL.
        headers: Optional request headers.
        params: Optional query-string parameters.

    Returns:
        The parsed JSON body.

    Raises:
        FetchError: If the API returns a non-success HTTP status.
    """
    response = requests.get(url, headers=headers, params=params)
    if not response.ok:
        raise FetchError(f"GET {url} -> HTTP {response.status_code}: {response.text}")
    return response.json()


def throttle(min_seconds_between_requests: float) -> None:
    """Sleep a fixed interval to keep a request rate under its limit.

    A stateless throttle: call it immediately before each request to a
    rate-limited API. The fixed sleep guarantees the rate regardless of how long
    the previous request took.
    """
    time.sleep(min_seconds_between_requests)
