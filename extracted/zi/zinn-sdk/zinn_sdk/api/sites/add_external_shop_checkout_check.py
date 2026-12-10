from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_external_shop_checkout_check_body import AddExternalShopCheckoutCheckBody
from ...models.external_shop_check import ExternalShopCheck
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AddExternalShopCheckoutCheckBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/shop-checkout-checks",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ExternalShopCheck | None:
    if response.status_code == 201:
        response_201 = ExternalShopCheck.from_dict(response.json())

        return response_201

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ExternalShopCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddExternalShopCheckoutCheckBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ExternalShopCheck]:
    """Add a shop hosted elsewhere to the checkout check.

     Adds one shop by host name. Refused `422` when the host is not a public web address, the kind is not
    one of `shop_kinds`, or every purchased slot is used (buy another slot first); `409` when the host
    is already on the list.

    Args:
        org_id (UUID | Unset):
        body (AddExternalShopCheckoutCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ExternalShopCheck]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AddExternalShopCheckoutCheckBody,
    org_id: UUID | Unset = UNSET,
) -> ExternalShopCheck | None:
    """Add a shop hosted elsewhere to the checkout check.

     Adds one shop by host name. Refused `422` when the host is not a public web address, the kind is not
    one of `shop_kinds`, or every purchased slot is used (buy another slot first); `409` when the host
    is already on the list.

    Args:
        org_id (UUID | Unset):
        body (AddExternalShopCheckoutCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ExternalShopCheck
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddExternalShopCheckoutCheckBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ExternalShopCheck]:
    """Add a shop hosted elsewhere to the checkout check.

     Adds one shop by host name. Refused `422` when the host is not a public web address, the kind is not
    one of `shop_kinds`, or every purchased slot is used (buy another slot first); `409` when the host
    is already on the list.

    Args:
        org_id (UUID | Unset):
        body (AddExternalShopCheckoutCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ExternalShopCheck]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AddExternalShopCheckoutCheckBody,
    org_id: UUID | Unset = UNSET,
) -> ExternalShopCheck | None:
    """Add a shop hosted elsewhere to the checkout check.

     Adds one shop by host name. Refused `422` when the host is not a public web address, the kind is not
    one of `shop_kinds`, or every purchased slot is used (buy another slot first); `409` when the host
    is already on the list.

    Args:
        org_id (UUID | Unset):
        body (AddExternalShopCheckoutCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ExternalShopCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
