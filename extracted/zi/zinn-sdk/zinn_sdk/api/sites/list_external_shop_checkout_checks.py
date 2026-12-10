from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.external_shop_check_list import ExternalShopCheckList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/shop-checkout-checks",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ExternalShopCheckList | None:
    if response.status_code == 200:
        response_200 = ExternalShopCheckList.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ExternalShopCheckList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ExternalShopCheckList]:
    """Shops hosted elsewhere whose checkout page we check.

     The paid hourly checkout check (USD 5 a month per shop, bought as extra slots) for online shops that
    are NOT hosted with us. Same check as the free one on our own shops: it loads the checkout page
    only, places no order and never touches a payment gateway. A shop beyond the purchased slots is
    kept, shown with `covered: false` and not checked. `state` is `ok`, `failing` (two checks in a row
    failed) or `not_checked` (never read this as ok).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ExternalShopCheckList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ExternalShopCheckList | None:
    """Shops hosted elsewhere whose checkout page we check.

     The paid hourly checkout check (USD 5 a month per shop, bought as extra slots) for online shops that
    are NOT hosted with us. Same check as the free one on our own shops: it loads the checkout page
    only, places no order and never touches a payment gateway. A shop beyond the purchased slots is
    kept, shown with `covered: false` and not checked. `state` is `ok`, `failing` (two checks in a row
    failed) or `not_checked` (never read this as ok).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ExternalShopCheckList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[ExternalShopCheckList]:
    """Shops hosted elsewhere whose checkout page we check.

     The paid hourly checkout check (USD 5 a month per shop, bought as extra slots) for online shops that
    are NOT hosted with us. Same check as the free one on our own shops: it loads the checkout page
    only, places no order and never touches a payment gateway. A shop beyond the purchased slots is
    kept, shown with `covered: false` and not checked. `state` is `ok`, `failing` (two checks in a row
    failed) or `not_checked` (never read this as ok).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ExternalShopCheckList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> ExternalShopCheckList | None:
    """Shops hosted elsewhere whose checkout page we check.

     The paid hourly checkout check (USD 5 a month per shop, bought as extra slots) for online shops that
    are NOT hosted with us. Same check as the free one on our own shops: it loads the checkout page
    only, places no order and never touches a payment gateway. A shop beyond the purchased slots is
    kept, shown with `covered: false` and not checked. `state` is `ok`, `failing` (two checks in a row
    failed) or `not_checked` (never read this as ok).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ExternalShopCheckList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
