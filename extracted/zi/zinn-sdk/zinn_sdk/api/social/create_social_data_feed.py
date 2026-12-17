from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_data_feed import SocialDataFeed
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/analytics/feed",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialDataFeed | None:
    if response.status_code == 201:
        response_201 = SocialDataFeed.from_dict(response.json())

        return response_201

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialDataFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SocialDataFeed]:
    """Create the workspace's secret analytics CSV address (shown ONCE); any older address stops at once.

     The address answers GET /v1/public/social-feed/{token} with the same CSV as the export, with no
    sign-in, so Google Sheets =IMPORTDATA(...) and Looker Studio can read it. Only its SHA-256 is
    stored. Audited.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialDataFeed]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialDataFeed | None:
    """Create the workspace's secret analytics CSV address (shown ONCE); any older address stops at once.

     The address answers GET /v1/public/social-feed/{token} with the same CSV as the export, with no
    sign-in, so Google Sheets =IMPORTDATA(...) and Looker Studio can read it. Only its SHA-256 is
    stored. Audited.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialDataFeed
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SocialDataFeed]:
    """Create the workspace's secret analytics CSV address (shown ONCE); any older address stops at once.

     The address answers GET /v1/public/social-feed/{token} with the same CSV as the export, with no
    sign-in, so Google Sheets =IMPORTDATA(...) and Looker Studio can read it. Only its SHA-256 is
    stored. Audited.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialDataFeed]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SocialDataFeed | None:
    """Create the workspace's secret analytics CSV address (shown ONCE); any older address stops at once.

     The address answers GET /v1/public/social-feed/{token} with the same CSV as the export, with no
    sign-in, so Google Sheets =IMPORTDATA(...) and Looker Studio can read it. Only its SHA-256 is
    stored. Audited.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialDataFeed
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
