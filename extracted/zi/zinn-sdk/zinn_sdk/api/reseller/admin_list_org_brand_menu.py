from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_menu import BrandMenu
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orgs/{org_id}/brand/menu".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandMenu | Error | None:
    if response.status_code == 200:
        response_200 = BrandMenu.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BrandMenu | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BrandMenu | Error]:
    """A customer's custom navigation links, for staff.

     Every link on that customer's panel, plus the icons and limits the form needs. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them to add custom menu items"*. The customer half is
    `GET /v1/reseller/brand/menu`; this is the other half of that sentence.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMenu | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BrandMenu | Error | None:
    """A customer's custom navigation links, for staff.

     Every link on that customer's panel, plus the icons and limits the form needs. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them to add custom menu items"*. The customer half is
    `GET /v1/reseller/brand/menu`; this is the other half of that sentence.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMenu | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BrandMenu | Error]:
    """A customer's custom navigation links, for staff.

     Every link on that customer's panel, plus the icons and limits the form needs. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them to add custom menu items"*. The customer half is
    `GET /v1/reseller/brand/menu`; this is the other half of that sentence.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMenu | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BrandMenu | Error | None:
    """A customer's custom navigation links, for staff.

     Every link on that customer's panel, plus the icons and limits the form needs. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them to add custom menu items"*. The customer half is
    `GET /v1/reseller/brand/menu`; this is the other half of that sentence.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMenu | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
