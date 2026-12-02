from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_connect_status import StoreConnectStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    plugin_version: str | Unset = UNSET,
    wp_version: str | Unset = UNSET,
    integrations: str | Unset = UNSET,
    languages: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["plugin_version"] = plugin_version

    params["wp_version"] = wp_version

    params["integrations"] = integrations

    params["languages"] = languages

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/status",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreConnectStatus | None:
    if response.status_code == 200:
        response_200 = StoreConnectStatus.from_dict(response.json())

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
) -> Response[Error | StoreConnectStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    plugin_version: str | Unset = UNSET,
    wp_version: str | Unset = UNSET,
    integrations: str | Unset = UNSET,
    languages: str | Unset = UNSET,
) -> Response[Error | StoreConnectStatus]:
    """The store plugin reads its connection; doubles as the heartbeat.

     Store token only (`Authorization: Bearer zou_…`). Records `last_seen_at` and the reported versions
    and integrations. Missing, wrong and revoked tokens are one answer (401).

    Args:
        plugin_version (str | Unset):
        wp_version (str | Unset):
        integrations (str | Unset):
        languages (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConnectStatus]
    """

    kwargs = _get_kwargs(
        plugin_version=plugin_version,
        wp_version=wp_version,
        integrations=integrations,
        languages=languages,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    plugin_version: str | Unset = UNSET,
    wp_version: str | Unset = UNSET,
    integrations: str | Unset = UNSET,
    languages: str | Unset = UNSET,
) -> Error | StoreConnectStatus | None:
    """The store plugin reads its connection; doubles as the heartbeat.

     Store token only (`Authorization: Bearer zou_…`). Records `last_seen_at` and the reported versions
    and integrations. Missing, wrong and revoked tokens are one answer (401).

    Args:
        plugin_version (str | Unset):
        wp_version (str | Unset):
        integrations (str | Unset):
        languages (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConnectStatus
    """

    return sync_detailed(
        client=client,
        plugin_version=plugin_version,
        wp_version=wp_version,
        integrations=integrations,
        languages=languages,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    plugin_version: str | Unset = UNSET,
    wp_version: str | Unset = UNSET,
    integrations: str | Unset = UNSET,
    languages: str | Unset = UNSET,
) -> Response[Error | StoreConnectStatus]:
    """The store plugin reads its connection; doubles as the heartbeat.

     Store token only (`Authorization: Bearer zou_…`). Records `last_seen_at` and the reported versions
    and integrations. Missing, wrong and revoked tokens are one answer (401).

    Args:
        plugin_version (str | Unset):
        wp_version (str | Unset):
        integrations (str | Unset):
        languages (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreConnectStatus]
    """

    kwargs = _get_kwargs(
        plugin_version=plugin_version,
        wp_version=wp_version,
        integrations=integrations,
        languages=languages,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    plugin_version: str | Unset = UNSET,
    wp_version: str | Unset = UNSET,
    integrations: str | Unset = UNSET,
    languages: str | Unset = UNSET,
) -> Error | StoreConnectStatus | None:
    """The store plugin reads its connection; doubles as the heartbeat.

     Store token only (`Authorization: Bearer zou_…`). Records `last_seen_at` and the reported versions
    and integrations. Missing, wrong and revoked tokens are one answer (401).

    Args:
        plugin_version (str | Unset):
        wp_version (str | Unset):
        integrations (str | Unset):
        languages (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreConnectStatus
    """

    return (
        await asyncio_detailed(
            client=client,
            plugin_version=plugin_version,
            wp_version=wp_version,
            integrations=integrations,
            languages=languages,
        )
    ).parsed
