from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vertical import MarketplaceVertical
from ...models.marketplace_vertical_update import MarketplaceVerticalUpdate
from ...types import Response


def _get_kwargs(
    marketplace_id: UUID,
    *,
    body: MarketplaceVerticalUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/marketplaces/{marketplace_id}".format(
            marketplace_id=quote(str(marketplace_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVertical | None:
    if response.status_code == 200:
        response_200 = MarketplaceVertical.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceVertical]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    marketplace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerticalUpdate,
) -> Response[Error | MarketplaceVertical]:
    """Edit or archive a vertical (staff).

     The key is permanent and there is **no DELETE**. docs/78 section 4.5 - a vertical with listings
    behind it is archived, because its public URLs must keep resolving. A dead URL costs rankings and
    re-creating the row does not bring them back.

    Args:
        marketplace_id (UUID):
        body (MarketplaceVerticalUpdate): Any subset except the key, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVertical]
    """

    kwargs = _get_kwargs(
        marketplace_id=marketplace_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    marketplace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerticalUpdate,
) -> Error | MarketplaceVertical | None:
    """Edit or archive a vertical (staff).

     The key is permanent and there is **no DELETE**. docs/78 section 4.5 - a vertical with listings
    behind it is archived, because its public URLs must keep resolving. A dead URL costs rankings and
    re-creating the row does not bring them back.

    Args:
        marketplace_id (UUID):
        body (MarketplaceVerticalUpdate): Any subset except the key, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVertical
    """

    return sync_detailed(
        marketplace_id=marketplace_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    marketplace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerticalUpdate,
) -> Response[Error | MarketplaceVertical]:
    """Edit or archive a vertical (staff).

     The key is permanent and there is **no DELETE**. docs/78 section 4.5 - a vertical with listings
    behind it is archived, because its public URLs must keep resolving. A dead URL costs rankings and
    re-creating the row does not bring them back.

    Args:
        marketplace_id (UUID):
        body (MarketplaceVerticalUpdate): Any subset except the key, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVertical]
    """

    kwargs = _get_kwargs(
        marketplace_id=marketplace_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    marketplace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerticalUpdate,
) -> Error | MarketplaceVertical | None:
    """Edit or archive a vertical (staff).

     The key is permanent and there is **no DELETE**. docs/78 section 4.5 - a vertical with listings
    behind it is archived, because its public URLs must keep resolving. A dead URL costs rankings and
    re-creating the row does not bring them back.

    Args:
        marketplace_id (UUID):
        body (MarketplaceVerticalUpdate): Any subset except the key, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVertical
    """

    return (
        await asyncio_detailed(
            marketplace_id=marketplace_id,
            client=client,
            body=body,
        )
    ).parsed
