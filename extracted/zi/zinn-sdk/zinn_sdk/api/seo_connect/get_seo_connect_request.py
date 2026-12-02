from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_connect_request import SeoConnectRequest
from ...types import Response


def _get_kwargs(
    user_code: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connect/requests/{user_code}".format(
            user_code=quote(str(user_code), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoConnectRequest | None:
    if response.status_code == 200:
        response_200 = SeoConnectRequest.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoConnectRequest]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    user_code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoConnectRequest]:
    """Read a pending site connection request (the approval page).

     The dashboard's approval page (`/connect/seo?code=`) reads this after Keycloak signed the person in.
    `approvable_org_ids` are the organizations where they hold `billing.payment.manage`, the permission
    a site that spends the org's credits needs. An unknown, used or expired code is `404`. 60 look-ups
    or answers per person per hour.

    Args:
        user_code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectRequest]
    """

    kwargs = _get_kwargs(
        user_code=user_code,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    user_code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoConnectRequest | None:
    """Read a pending site connection request (the approval page).

     The dashboard's approval page (`/connect/seo?code=`) reads this after Keycloak signed the person in.
    `approvable_org_ids` are the organizations where they hold `billing.payment.manage`, the permission
    a site that spends the org's credits needs. An unknown, used or expired code is `404`. 60 look-ups
    or answers per person per hour.

    Args:
        user_code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectRequest
    """

    return sync_detailed(
        user_code=user_code,
        client=client,
    ).parsed


async def asyncio_detailed(
    user_code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoConnectRequest]:
    """Read a pending site connection request (the approval page).

     The dashboard's approval page (`/connect/seo?code=`) reads this after Keycloak signed the person in.
    `approvable_org_ids` are the organizations where they hold `billing.payment.manage`, the permission
    a site that spends the org's credits needs. An unknown, used or expired code is `404`. 60 look-ups
    or answers per person per hour.

    Args:
        user_code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectRequest]
    """

    kwargs = _get_kwargs(
        user_code=user_code,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    user_code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoConnectRequest | None:
    """Read a pending site connection request (the approval page).

     The dashboard's approval page (`/connect/seo?code=`) reads this after Keycloak signed the person in.
    `approvable_org_ids` are the organizations where they hold `billing.payment.manage`, the permission
    a site that spends the org's credits needs. An unknown, used or expired code is `404`. 60 look-ups
    or answers per person per hour.

    Args:
        user_code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectRequest
    """

    return (
        await asyncio_detailed(
            user_code=user_code,
            client=client,
        )
    ).parsed
