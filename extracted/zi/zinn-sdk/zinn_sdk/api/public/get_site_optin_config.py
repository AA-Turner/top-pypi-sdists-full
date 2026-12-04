from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_optin_config import SiteOptinConfig
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    host: str,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["host"] = host

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/site-optin/config",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteOptinConfig | None:
    if response.status_code == 200:
        response_200 = SiteOptinConfig.from_dict(response.json())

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
) -> Response[Error | SiteOptinConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    host: str,
    locale: str | Unset = UNSET,
) -> Response[Error | SiteOptinConfig]:
    """Whether a hosted site shows the visitor offers box, and its exact wording.

     **Anonymous**, read by the forms on a site we host. `enabled: false` (or any failure) means render
    NO box. An unknown host answers `enabled: false` with 200, never a 404, so this is no oracle for
    which domains we host. `wording.version` names the exact text shown; ingest refuses a version that
    was never served. Cached for 300 s (`Cache-Control: public, max-age=300`, CORS `*`), so an "off"
    removes the box within five minutes everywhere, and ingest refuses at once.

    Args:
        host (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinConfig]
    """

    kwargs = _get_kwargs(
        host=host,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    host: str,
    locale: str | Unset = UNSET,
) -> Error | SiteOptinConfig | None:
    """Whether a hosted site shows the visitor offers box, and its exact wording.

     **Anonymous**, read by the forms on a site we host. `enabled: false` (or any failure) means render
    NO box. An unknown host answers `enabled: false` with 200, never a 404, so this is no oracle for
    which domains we host. `wording.version` names the exact text shown; ingest refuses a version that
    was never served. Cached for 300 s (`Cache-Control: public, max-age=300`, CORS `*`), so an "off"
    removes the box within five minutes everywhere, and ingest refuses at once.

    Args:
        host (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinConfig
    """

    return sync_detailed(
        client=client,
        host=host,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    host: str,
    locale: str | Unset = UNSET,
) -> Response[Error | SiteOptinConfig]:
    """Whether a hosted site shows the visitor offers box, and its exact wording.

     **Anonymous**, read by the forms on a site we host. `enabled: false` (or any failure) means render
    NO box. An unknown host answers `enabled: false` with 200, never a 404, so this is no oracle for
    which domains we host. `wording.version` names the exact text shown; ingest refuses a version that
    was never served. Cached for 300 s (`Cache-Control: public, max-age=300`, CORS `*`), so an "off"
    removes the box within five minutes everywhere, and ingest refuses at once.

    Args:
        host (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinConfig]
    """

    kwargs = _get_kwargs(
        host=host,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    host: str,
    locale: str | Unset = UNSET,
) -> Error | SiteOptinConfig | None:
    """Whether a hosted site shows the visitor offers box, and its exact wording.

     **Anonymous**, read by the forms on a site we host. `enabled: false` (or any failure) means render
    NO box. An unknown host answers `enabled: false` with 200, never a 404, so this is no oracle for
    which domains we host. `wording.version` names the exact text shown; ingest refuses a version that
    was never served. Cached for 300 s (`Cache-Control: public, max-age=300`, CORS `*`), so an "off"
    removes the box within five minutes everywhere, and ingest refuses at once.

    Args:
        host (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinConfig
    """

    return (
        await asyncio_detailed(
            client=client,
            host=host,
            locale=locale,
        )
    ).parsed
