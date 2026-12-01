from typing import Any

from dlt.sources.helpers import requests

from exceptions import FetchError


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
        raise FetchError(
            f"GET {url} -> HTTP {response.status_code}: {response.text}"
        )
    return response.json()
