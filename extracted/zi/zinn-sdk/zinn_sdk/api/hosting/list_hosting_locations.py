from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_hosting_locations_response_200 import ListHostingLocationsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/hosting/locations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListHostingLocationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListHostingLocationsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListHostingLocationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Error | ListHostingLocationsResponse200]:
    """List the data centres a new site may be created in.

     Every data centre a new site may be placed in: the regions of our own fleet that currently have a
    worker able to take the site — active, accepting deploys, not full, serving the line, in the pool
    its sites are placed in. ⚖️ Owner ruling 2026-09-22: only regions with real fleet capacity are
    offered, so the managed-range (resold) locations this endpoint also returned until then are no
    longer offered. The same list, with city and name key, is `listHostingRegions`. The answer carries
    no tenant scope; it is authenticated only because it describes our estate rather than being
    marketing copy.

    An empty list is a real answer, not an error: nothing is activated and no fleet worker can take the
    site, a managed-range location could not be pinned with the configuration present, or the line is
    one we do not offer a choice on. The client must then hide the picker and let the default placement
    apply — it must never substitute a list of its own, because creating a site in a location we have
    not activated is refused by the vendor after the customer has chosen, and a fleet region with no box
    behind it fails in placement for the same reason.

    `code` is the placement identifier (`lhr`, `nbg1`) and the suffix of the i18n key the client
    renders; `country` is ISO-3166 alpha-2 for a decorative flag. There is deliberately **no display
    name** — location names are translated like every other user-facing string, and a flag is never the
    accessible name.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListHostingLocationsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Error | ListHostingLocationsResponse200 | None:
    """List the data centres a new site may be created in.

     Every data centre a new site may be placed in: the regions of our own fleet that currently have a
    worker able to take the site — active, accepting deploys, not full, serving the line, in the pool
    its sites are placed in. ⚖️ Owner ruling 2026-09-22: only regions with real fleet capacity are
    offered, so the managed-range (resold) locations this endpoint also returned until then are no
    longer offered. The same list, with city and name key, is `listHostingRegions`. The answer carries
    no tenant scope; it is authenticated only because it describes our estate rather than being
    marketing copy.

    An empty list is a real answer, not an error: nothing is activated and no fleet worker can take the
    site, a managed-range location could not be pinned with the configuration present, or the line is
    one we do not offer a choice on. The client must then hide the picker and let the default placement
    apply — it must never substitute a list of its own, because creating a site in a location we have
    not activated is refused by the vendor after the customer has chosen, and a fleet region with no box
    behind it fails in placement for the same reason.

    `code` is the placement identifier (`lhr`, `nbg1`) and the suffix of the i18n key the client
    renders; `country` is ISO-3166 alpha-2 for a decorative flag. There is deliberately **no display
    name** — location names are translated like every other user-facing string, and a flag is never the
    accessible name.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListHostingLocationsResponse200
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Response[Error | ListHostingLocationsResponse200]:
    """List the data centres a new site may be created in.

     Every data centre a new site may be placed in: the regions of our own fleet that currently have a
    worker able to take the site — active, accepting deploys, not full, serving the line, in the pool
    its sites are placed in. ⚖️ Owner ruling 2026-09-22: only regions with real fleet capacity are
    offered, so the managed-range (resold) locations this endpoint also returned until then are no
    longer offered. The same list, with city and name key, is `listHostingRegions`. The answer carries
    no tenant scope; it is authenticated only because it describes our estate rather than being
    marketing copy.

    An empty list is a real answer, not an error: nothing is activated and no fleet worker can take the
    site, a managed-range location could not be pinned with the configuration present, or the line is
    one we do not offer a choice on. The client must then hide the picker and let the default placement
    apply — it must never substitute a list of its own, because creating a site in a location we have
    not activated is refused by the vendor after the customer has chosen, and a fleet region with no box
    behind it fails in placement for the same reason.

    `code` is the placement identifier (`lhr`, `nbg1`) and the suffix of the i18n key the client
    renders; `country` is ISO-3166 alpha-2 for a decorative flag. There is deliberately **no display
    name** — location names are translated like every other user-facing string, and a flag is never the
    accessible name.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListHostingLocationsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
) -> Error | ListHostingLocationsResponse200 | None:
    """List the data centres a new site may be created in.

     Every data centre a new site may be placed in: the regions of our own fleet that currently have a
    worker able to take the site — active, accepting deploys, not full, serving the line, in the pool
    its sites are placed in. ⚖️ Owner ruling 2026-09-22: only regions with real fleet capacity are
    offered, so the managed-range (resold) locations this endpoint also returned until then are no
    longer offered. The same list, with city and name key, is `listHostingRegions`. The answer carries
    no tenant scope; it is authenticated only because it describes our estate rather than being
    marketing copy.

    An empty list is a real answer, not an error: nothing is activated and no fleet worker can take the
    site, a managed-range location could not be pinned with the configuration present, or the line is
    one we do not offer a choice on. The client must then hide the picker and let the default placement
    apply — it must never substitute a list of its own, because creating a site in a location we have
    not activated is refused by the vendor after the customer has chosen, and a fleet region with no box
    behind it fails in placement for the same reason.

    `code` is the placement identifier (`lhr`, `nbg1`) and the suffix of the i18n key the client
    renders; `country` is ISO-3166 alpha-2 for a decorative flag. There is deliberately **no display
    name** — location names are translated like every other user-facing string, and a flag is never the
    accessible name.

    Args:
        product_line (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListHostingLocationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
        )
    ).parsed
