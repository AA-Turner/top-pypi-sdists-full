from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_lookup_quota import SeoLookupQuota
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo/quota",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoLookupQuota | None:
    if response.status_code == 200:
        response_200 = SeoLookupQuota.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoLookupQuota]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoLookupQuota]:
    """The research allowance for this account.

     How many domain lookups this plan includes each day, how many are left, any purchased lookups still
    unspent, and what buying more costs.

    `can_look_up` is authoritative and is **not** the same as `remaining > 0`: an account that is
    suspended or unpaid may have lookups left and still not be permitted to spend them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLookupQuota]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoLookupQuota | None:
    """The research allowance for this account.

     How many domain lookups this plan includes each day, how many are left, any purchased lookups still
    unspent, and what buying more costs.

    `can_look_up` is authoritative and is **not** the same as `remaining > 0`: an account that is
    suspended or unpaid may have lookups left and still not be permitted to spend them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLookupQuota
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoLookupQuota]:
    """The research allowance for this account.

     How many domain lookups this plan includes each day, how many are left, any purchased lookups still
    unspent, and what buying more costs.

    `can_look_up` is authoritative and is **not** the same as `remaining > 0`: an account that is
    suspended or unpaid may have lookups left and still not be permitted to spend them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLookupQuota]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoLookupQuota | None:
    """The research allowance for this account.

     How many domain lookups this plan includes each day, how many are left, any purchased lookups still
    unspent, and what buying more costs.

    `can_look_up` is authoritative and is **not** the same as `remaining > 0`: an account that is
    suspended or unpaid may have lookups left and still not be permitted to spend them.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLookupQuota
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
