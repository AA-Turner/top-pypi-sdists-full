from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_deletion_policy import SiteDeletionPolicy
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/site-deletion-policy",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDeletionPolicy | None:
    if response.status_code == 200:
        response_200 = SiteDeletionPolicy.from_dict(response.json())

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
) -> Response[Error | SiteDeletionPolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDeletionPolicy]:
    """The platform's site-deletion grace period.

     How many days pass between a customer confirming a deletion and the teardown running.

    `configured` says whether the number comes from a decision somebody took or from the fallback nobody
    has touched — the same figure means different things, and a screen showing only the number cannot
    tell an operator which it is looking at.

    Requires staff `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletionPolicy]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDeletionPolicy | None:
    """The platform's site-deletion grace period.

     How many days pass between a customer confirming a deletion and the teardown running.

    `configured` says whether the number comes from a decision somebody took or from the fallback nobody
    has touched — the same figure means different things, and a screen showing only the number cannot
    tell an operator which it is looking at.

    Requires staff `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletionPolicy
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDeletionPolicy]:
    """The platform's site-deletion grace period.

     How many days pass between a customer confirming a deletion and the teardown running.

    `configured` says whether the number comes from a decision somebody took or from the fallback nobody
    has touched — the same figure means different things, and a screen showing only the number cannot
    tell an operator which it is looking at.

    Requires staff `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletionPolicy]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDeletionPolicy | None:
    """The platform's site-deletion grace period.

     How many days pass between a customer confirming a deletion and the teardown running.

    `configured` says whether the number comes from a decision somebody took or from the fallback nobody
    has touched — the same figure means different things, and a screen showing only the number cannot
    tell an operator which it is looking at.

    Requires staff `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletionPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
