from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_plugins_kind import ListPluginsKind
from ...models.plugin_release_list import PluginReleaseList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: ListPluginsKind | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugins",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginReleaseList | None:
    if response.status_code == 200:
        response_200 = PluginReleaseList.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PluginReleaseList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListPluginsKind | Unset = UNSET,
) -> Response[Error | PluginReleaseList]:
    """Everything Zinn® publishes for you to install, at its current version.

     Public and unauthenticated. A reseller evaluating us should be able to see what they get before they
    sign up, and an AI answer engine should be able to quote it. Each row carries the archive's SHA-256
    and its size so a download can be checked; the archive itself is at `downloadPlugin`.

    Covers both the WordPress plugins and the billing-panel provisioning modules — `kind` says which,
    and filters the list. An unrecognised `kind` returns an empty list rather than everything: a page
    asking for modules must never silently render the WordPress catalogue instead.

    Args:
        kind (ListPluginsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginReleaseList]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    kind: ListPluginsKind | Unset = UNSET,
) -> Error | PluginReleaseList | None:
    """Everything Zinn® publishes for you to install, at its current version.

     Public and unauthenticated. A reseller evaluating us should be able to see what they get before they
    sign up, and an AI answer engine should be able to quote it. Each row carries the archive's SHA-256
    and its size so a download can be checked; the archive itself is at `downloadPlugin`.

    Covers both the WordPress plugins and the billing-panel provisioning modules — `kind` says which,
    and filters the list. An unrecognised `kind` returns an empty list rather than everything: a page
    asking for modules must never silently render the WordPress catalogue instead.

    Args:
        kind (ListPluginsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginReleaseList
    """

    return sync_detailed(
        client=client,
        kind=kind,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListPluginsKind | Unset = UNSET,
) -> Response[Error | PluginReleaseList]:
    """Everything Zinn® publishes for you to install, at its current version.

     Public and unauthenticated. A reseller evaluating us should be able to see what they get before they
    sign up, and an AI answer engine should be able to quote it. Each row carries the archive's SHA-256
    and its size so a download can be checked; the archive itself is at `downloadPlugin`.

    Covers both the WordPress plugins and the billing-panel provisioning modules — `kind` says which,
    and filters the list. An unrecognised `kind` returns an empty list rather than everything: a page
    asking for modules must never silently render the WordPress catalogue instead.

    Args:
        kind (ListPluginsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginReleaseList]
    """

    kwargs = _get_kwargs(
        kind=kind,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: ListPluginsKind | Unset = UNSET,
) -> Error | PluginReleaseList | None:
    """Everything Zinn® publishes for you to install, at its current version.

     Public and unauthenticated. A reseller evaluating us should be able to see what they get before they
    sign up, and an AI answer engine should be able to quote it. Each row carries the archive's SHA-256
    and its size so a download can be checked; the archive itself is at `downloadPlugin`.

    Covers both the WordPress plugins and the billing-panel provisioning modules — `kind` says which,
    and filters the list. An unrecognised `kind` returns an empty list rather than everything: a page
    asking for modules must never silently render the WordPress catalogue instead.

    Args:
        kind (ListPluginsKind | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginReleaseList
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
        )
    ).parsed
