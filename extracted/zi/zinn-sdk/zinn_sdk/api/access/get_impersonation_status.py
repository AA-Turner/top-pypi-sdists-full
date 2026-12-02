from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.impersonation_status import ImpersonationStatus
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/access/impersonation/current",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ImpersonationStatus | None:
    if response.status_code == 200:
        response_200 = ImpersonationStatus.from_dict(response.json())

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
) -> Response[Error | ImpersonationStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ImpersonationStatus]:
    """The current impersonation status (drives the banner).

     Whether the calling session is an impersonation, and if so who (the real staff actor), which org,
    and when it expires — the source for the non-dismissable `"you are viewing as <customer>"` banner.
    Any authenticated caller may ask; a normal session gets `active: false`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationStatus]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ImpersonationStatus | None:
    """The current impersonation status (drives the banner).

     Whether the calling session is an impersonation, and if so who (the real staff actor), which org,
    and when it expires — the source for the non-dismissable `"you are viewing as <customer>"` banner.
    Any authenticated caller may ask; a normal session gets `active: false`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationStatus
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ImpersonationStatus]:
    """The current impersonation status (drives the banner).

     Whether the calling session is an impersonation, and if so who (the real staff actor), which org,
    and when it expires — the source for the non-dismissable `"you are viewing as <customer>"` banner.
    Any authenticated caller may ask; a normal session gets `active: false`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImpersonationStatus]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ImpersonationStatus | None:
    """The current impersonation status (drives the banner).

     Whether the calling session is an impersonation, and if so who (the real staff actor), which org,
    and when it expires — the source for the non-dismissable `"you are viewing as <customer>"` banner.
    Any authenticated caller may ask; a normal session gets `active: false`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImpersonationStatus
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
