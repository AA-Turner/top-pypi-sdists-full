from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_menu_item import BrandMenuItem
from ...models.brand_menu_item_input import BrandMenuItemInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    item_id: UUID,
    *,
    body: BrandMenuItemInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/orgs/{org_id}/brand/menu/{item_id}".format(
            org_id=quote(str(org_id), safe=""),
            item_id=quote(str(item_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandMenuItem | Error | None:
    if response.status_code == 200:
        response_200 = BrandMenuItem.from_dict(response.json())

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
) -> Response[BrandMenuItem | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BrandMenuItemInput,
) -> Response[BrandMenuItem | Error]:
    """Change one of a customer's links, as staff.

     Replaces one navigation link. Gated on `reseller.wholesale.manage`.

    ⛔ Scoped to the organisation as well as to the id. Staff legitimately cross tenants, so row-level
    security is not the backstop here that it is on the customer endpoint — which makes that filter the
    only thing stopping a mistyped path segment editing a different customer's menu and answering 200.

    Args:
        org_id (UUID):
        item_id (UUID):
        body (BrandMenuItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMenuItem | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        item_id=item_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BrandMenuItemInput,
) -> BrandMenuItem | Error | None:
    """Change one of a customer's links, as staff.

     Replaces one navigation link. Gated on `reseller.wholesale.manage`.

    ⛔ Scoped to the organisation as well as to the id. Staff legitimately cross tenants, so row-level
    security is not the backstop here that it is on the customer endpoint — which makes that filter the
    only thing stopping a mistyped path segment editing a different customer's menu and answering 200.

    Args:
        org_id (UUID):
        item_id (UUID):
        body (BrandMenuItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMenuItem | Error
    """

    return sync_detailed(
        org_id=org_id,
        item_id=item_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BrandMenuItemInput,
) -> Response[BrandMenuItem | Error]:
    """Change one of a customer's links, as staff.

     Replaces one navigation link. Gated on `reseller.wholesale.manage`.

    ⛔ Scoped to the organisation as well as to the id. Staff legitimately cross tenants, so row-level
    security is not the backstop here that it is on the customer endpoint — which makes that filter the
    only thing stopping a mistyped path segment editing a different customer's menu and answering 200.

    Args:
        org_id (UUID):
        item_id (UUID):
        body (BrandMenuItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandMenuItem | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        item_id=item_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BrandMenuItemInput,
) -> BrandMenuItem | Error | None:
    """Change one of a customer's links, as staff.

     Replaces one navigation link. Gated on `reseller.wholesale.manage`.

    ⛔ Scoped to the organisation as well as to the id. Staff legitimately cross tenants, so row-level
    security is not the backstop here that it is on the customer endpoint — which makes that filter the
    only thing stopping a mistyped path segment editing a different customer's menu and answering 200.

    Args:
        org_id (UUID):
        item_id (UUID):
        body (BrandMenuItemInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandMenuItem | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            item_id=item_id,
            client=client,
            body=body,
        )
    ).parsed
