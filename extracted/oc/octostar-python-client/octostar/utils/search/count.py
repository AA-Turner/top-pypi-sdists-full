import json
from typing import Optional

import httpx

from ...client import Client, get_default_client
from ..commons import network_retry_strategy
from ..exceptions import ApiConnectionError


def _request(body: dict, client: Client) -> dict:
    count_search = {**body, "size": 0, "track_total_hits": True}
    return {
        "url": f"{client.get_base_url_v1()}/api/v1/search_api/{client.ontology}/_msearch",
        "content": "{}\n" + json.dumps(count_search) + "\n",
        "headers": {
            "Content-Type": "application/x-ndjson",
            "Authorization": f"Bearer {client.token}",  # pyright: ignore[reportAttributeAccessIssue]
            "x-ontology": client.ontology,
        },
    }


def _parse(response: httpx.Response) -> dict:
    if response.status_code != 200:
        raise ConnectionError(
            f"Could not fetch data from search engine (status code {response.status_code}), responded with\n"
            + str(response.content)
        )
    try:
        search = response.json()["responses"][0]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise ConnectionError(
            "Could not fetch data from search engine (failed to parse response), responded with\n"
            + str(response.content)
        ) from error
    if "error" in search or search.get("status", 200) != 200:
        raise ConnectionError(
            "Could not fetch data from search engine, (errors), responded with\n"
            + str(response.content)
        )
    if search.get("timed_out") or search.get("terminated_early"):
        raise ConnectionError(
            "Could not fetch data from search engine (search stopped before counting every match), responded with\n"
            + str(response.content)
        )
    return {"count": search["hits"]["total"]["value"], "_shards": search["_shards"]}


def sync(body: dict, timeout: Optional[float] = 30.0, client: Optional[Client] = None):
    """
    # Make a request for a count query to the search engine.

    ## Arguments
    - `body`: The body for the search request. It holds the query part of a search body.
    - `timeout`: The timeout for the connection to the search engine. Can be set to "None" for no enforced timeout.
    - `client`: The Client with which to connect to Octostar. If None, the default one is used.

    ## Returns
    A dictionary with the exact number of matching records in `count`, and the shard summary in `_shards`.

    ## Raises
    - `ApiConnectionError`: If the query was unsuccessful.
    """
    if not client:
        client = get_default_client()
    response = None
    try:
        for attempt in network_retry_strategy():
            with attempt:
                with httpx.Client() as httpx_client:
                    response = httpx_client.post(
                        **_request(body, client), timeout=timeout
                    )
                    parsed = _parse(response)
    except Exception:
        raise ApiConnectionError("count", response, client)
    return parsed


async def asyncio(
    body: dict, timeout: Optional[float] = 30.0, client: Optional[Client] = None
):
    """
    # Make asynchronously a request for a count query to the search engine.

    ## Arguments
    - `body`: The body for the search request. It holds the query part of a search body.
    - `timeout`: The timeout for the connection to the search engine. Can be set to "None" for no enforced timeout.
    - `client`: The Client with which to connect to Octostar. If None, the default one is used.

    ## Returns
    A dictionary with the exact number of matching records in `count`, and the shard summary in `_shards`.

    ## Raises
    - `ApiConnectionError`: If the query was unsuccessful.
    """
    if not client:
        client = get_default_client()
    response = None
    try:
        for attempt in network_retry_strategy():
            with attempt:
                async with httpx.AsyncClient() as httpx_client:
                    response = await httpx_client.post(
                        **_request(body, client), timeout=timeout
                    )
                    parsed = _parse(response)
    except Exception:
        raise ApiConnectionError("count", response, client)
    return parsed
