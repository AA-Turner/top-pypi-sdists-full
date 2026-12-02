from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ads_connection_update import AdminAdsConnectionUpdate
from ...models.error import Error
from ...models.update_admin_ads_connection_response_200 import UpdateAdminAdsConnectionResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdminAdsConnectionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/ads/connections/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdminAdsConnectionResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdminAdsConnectionResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpdateAdminAdsConnectionResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAdsConnectionUpdate,
) -> Response[Error | UpdateAdminAdsConnectionResponse200]:
    """Change a connection's label, status, modes or spend ceilings (audited).

     Audit action `ads.connection_update`. `modes` sets `off`, `approve` (approve first, the default) or
    `auto` per action class; a class left out keeps its mode. A Google Ads write whose class is not
    `auto` is refused before it is sent. Ceilings are integer minor units of `ceiling_currency`. The
    house connection cannot be paused here. Requires `campaigns.manage`.

    Args:
        connection_id (UUID):
        body (AdminAdsConnectionUpdate): A refused setting is named in its own words (VERIFY-
            OFFERFIT): each field's `422` code is the one whose copy names that setting
            (`badOfferProfile`, `badPacingSetting`, `badCtaWords`, …); only the new-country fields
            keep `badLimit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminAdsConnectionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAdsConnectionUpdate,
) -> Error | UpdateAdminAdsConnectionResponse200 | None:
    """Change a connection's label, status, modes or spend ceilings (audited).

     Audit action `ads.connection_update`. `modes` sets `off`, `approve` (approve first, the default) or
    `auto` per action class; a class left out keeps its mode. A Google Ads write whose class is not
    `auto` is refused before it is sent. Ceilings are integer minor units of `ceiling_currency`. The
    house connection cannot be paused here. Requires `campaigns.manage`.

    Args:
        connection_id (UUID):
        body (AdminAdsConnectionUpdate): A refused setting is named in its own words (VERIFY-
            OFFERFIT): each field's `422` code is the one whose copy names that setting
            (`badOfferProfile`, `badPacingSetting`, `badCtaWords`, …); only the new-country fields
            keep `badLimit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminAdsConnectionResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAdsConnectionUpdate,
) -> Response[Error | UpdateAdminAdsConnectionResponse200]:
    """Change a connection's label, status, modes or spend ceilings (audited).

     Audit action `ads.connection_update`. `modes` sets `off`, `approve` (approve first, the default) or
    `auto` per action class; a class left out keeps its mode. A Google Ads write whose class is not
    `auto` is refused before it is sent. Ceilings are integer minor units of `ceiling_currency`. The
    house connection cannot be paused here. Requires `campaigns.manage`.

    Args:
        connection_id (UUID):
        body (AdminAdsConnectionUpdate): A refused setting is named in its own words (VERIFY-
            OFFERFIT): each field's `422` code is the one whose copy names that setting
            (`badOfferProfile`, `badPacingSetting`, `badCtaWords`, …); only the new-country fields
            keep `badLimit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminAdsConnectionResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAdsConnectionUpdate,
) -> Error | UpdateAdminAdsConnectionResponse200 | None:
    """Change a connection's label, status, modes or spend ceilings (audited).

     Audit action `ads.connection_update`. `modes` sets `off`, `approve` (approve first, the default) or
    `auto` per action class; a class left out keeps its mode. A Google Ads write whose class is not
    `auto` is refused before it is sent. Ceilings are integer minor units of `ceiling_currency`. The
    house connection cannot be paused here. Requires `campaigns.manage`.

    Args:
        connection_id (UUID):
        body (AdminAdsConnectionUpdate): A refused setting is named in its own words (VERIFY-
            OFFERFIT): each field's `422` code is the one whose copy names that setting
            (`badOfferProfile`, `badPacingSetting`, `badCtaWords`, …); only the new-country fields
            keep `badLimit`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminAdsConnectionResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
