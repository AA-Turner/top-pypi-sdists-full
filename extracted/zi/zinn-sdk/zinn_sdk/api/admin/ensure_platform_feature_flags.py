from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ensure_platform_feature_flags_response_201 import EnsurePlatformFeatureFlagsResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/feature-flags",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EnsurePlatformFeatureFlagsResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = EnsurePlatformFeatureFlagsResponse201.from_dict(response.json())

        return response_201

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
) -> Response[EnsurePlatformFeatureFlagsResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EnsurePlatformFeatureFlagsResponse201 | Error]:
    """Create the two flags the platform ships with, if they are missing.

     ⛔ It never overwrites a flag that already exists. A staff member who has put an organisation on the
    `surveys-enabled` deny list has made a decision, and an idempotent "ensure" that rewrote the whole
    flag would silently un-silence that customer on the next call. Requires staff + `analytics.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnsurePlatformFeatureFlagsResponse201 | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> EnsurePlatformFeatureFlagsResponse201 | Error | None:
    """Create the two flags the platform ships with, if they are missing.

     ⛔ It never overwrites a flag that already exists. A staff member who has put an organisation on the
    `surveys-enabled` deny list has made a decision, and an idempotent "ensure" that rewrote the whole
    flag would silently un-silence that customer on the next call. Requires staff + `analytics.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnsurePlatformFeatureFlagsResponse201 | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[EnsurePlatformFeatureFlagsResponse201 | Error]:
    """Create the two flags the platform ships with, if they are missing.

     ⛔ It never overwrites a flag that already exists. A staff member who has put an organisation on the
    `surveys-enabled` deny list has made a decision, and an idempotent "ensure" that rewrote the whole
    flag would silently un-silence that customer on the next call. Requires staff + `analytics.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnsurePlatformFeatureFlagsResponse201 | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> EnsurePlatformFeatureFlagsResponse201 | Error | None:
    """Create the two flags the platform ships with, if they are missing.

     ⛔ It never overwrites a flag that already exists. A staff member who has put an organisation on the
    `surveys-enabled` deny list has made a decision, and an idempotent "ensure" that rewrote the whole
    flag would silently un-silence that customer on the next call. Requires staff + `analytics.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnsurePlatformFeatureFlagsResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
