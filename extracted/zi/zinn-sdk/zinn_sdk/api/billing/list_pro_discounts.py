from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pro_discount_list import ProDiscountList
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
        "url": "/v1/pro-discounts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProDiscountList | None:
    if response.status_code == 200:
        response_200 = ProDiscountList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProDiscountList]:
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
) -> Response[Error | ProDiscountList]:
    """Your hosting-customer discount on every Pro plugin, and your code for each.

     Hosting customers get **50% off the first payment** of any Zinn® Pro plugin, through one personal
    code per plugin. This lists every Pro plugin the discount covers (read from the plugin registry, so
    a newly released Pro appears here with no change), whether your account qualifies — a paid hosting
    plan, active, in good standing; trials do not qualify — and the code you already hold for each, if
    any.

    Requires `billing.view`. Never calls the store: a code redeemed a minute ago may still read `active`
    until you ask for it again or the daily upkeep reads the store.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProDiscountList]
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
) -> Error | ProDiscountList | None:
    """Your hosting-customer discount on every Pro plugin, and your code for each.

     Hosting customers get **50% off the first payment** of any Zinn® Pro plugin, through one personal
    code per plugin. This lists every Pro plugin the discount covers (read from the plugin registry, so
    a newly released Pro appears here with no change), whether your account qualifies — a paid hosting
    plan, active, in good standing; trials do not qualify — and the code you already hold for each, if
    any.

    Requires `billing.view`. Never calls the store: a code redeemed a minute ago may still read `active`
    until you ask for it again or the daily upkeep reads the store.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProDiscountList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ProDiscountList]:
    """Your hosting-customer discount on every Pro plugin, and your code for each.

     Hosting customers get **50% off the first payment** of any Zinn® Pro plugin, through one personal
    code per plugin. This lists every Pro plugin the discount covers (read from the plugin registry, so
    a newly released Pro appears here with no change), whether your account qualifies — a paid hosting
    plan, active, in good standing; trials do not qualify — and the code you already hold for each, if
    any.

    Requires `billing.view`. Never calls the store: a code redeemed a minute ago may still read `active`
    until you ask for it again or the daily upkeep reads the store.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProDiscountList]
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
) -> Error | ProDiscountList | None:
    """Your hosting-customer discount on every Pro plugin, and your code for each.

     Hosting customers get **50% off the first payment** of any Zinn® Pro plugin, through one personal
    code per plugin. This lists every Pro plugin the discount covers (read from the plugin registry, so
    a newly released Pro appears here with no change), whether your account qualifies — a paid hosting
    plan, active, in good standing; trials do not qualify — and the code you already hold for each, if
    any.

    Requires `billing.view`. Never calls the store: a code redeemed a minute ago may still read `active`
    until you ask for it again or the daily upkeep reads the store.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProDiscountList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
