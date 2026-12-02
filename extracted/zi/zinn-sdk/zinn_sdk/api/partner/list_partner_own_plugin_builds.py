from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_own_plugin_builds import PartnerOwnPluginBuilds
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    want: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["want"] = want

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/own-plugin-builds",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerOwnPluginBuilds | None:
    if response.status_code == 200:
        response_200 = PartnerOwnPluginBuilds.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerOwnPluginBuilds]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    want: str | Unset = UNSET,
) -> Response[Error | PartnerOwnPluginBuilds]:
    """Every published build of our WordPress plugins, by tree digest.

     For a partner platform (V1) that exempts our own plugins from its customers' file and disk
    allowances (owner ruling 2026-10-01): a plugin folder is exempt only when its tree digest equals the
    digest of a build we published (our release channel, Freemius free and premium builds,
    WordPress.org). The digest is SHA-256 over every directory, every file's path and size, and the
    content of each top-level `.php` file, prefixed with `digest_version`.

    `want` names folder versions the partner saw on its own sites that this list lacks (`dir@version`,
    comma-separated, at most 200). They are queued and looked up at our sources by our hourly sweep,
    never during this request; `queued` counts the new ones. Requires a partner key holding
    `partner.plugins`. Rate-limited.

    Args:
        want (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOwnPluginBuilds]
    """

    kwargs = _get_kwargs(
        want=want,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    want: str | Unset = UNSET,
) -> Error | PartnerOwnPluginBuilds | None:
    """Every published build of our WordPress plugins, by tree digest.

     For a partner platform (V1) that exempts our own plugins from its customers' file and disk
    allowances (owner ruling 2026-10-01): a plugin folder is exempt only when its tree digest equals the
    digest of a build we published (our release channel, Freemius free and premium builds,
    WordPress.org). The digest is SHA-256 over every directory, every file's path and size, and the
    content of each top-level `.php` file, prefixed with `digest_version`.

    `want` names folder versions the partner saw on its own sites that this list lacks (`dir@version`,
    comma-separated, at most 200). They are queued and looked up at our sources by our hourly sweep,
    never during this request; `queued` counts the new ones. Requires a partner key holding
    `partner.plugins`. Rate-limited.

    Args:
        want (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOwnPluginBuilds
    """

    return sync_detailed(
        client=client,
        want=want,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    want: str | Unset = UNSET,
) -> Response[Error | PartnerOwnPluginBuilds]:
    """Every published build of our WordPress plugins, by tree digest.

     For a partner platform (V1) that exempts our own plugins from its customers' file and disk
    allowances (owner ruling 2026-10-01): a plugin folder is exempt only when its tree digest equals the
    digest of a build we published (our release channel, Freemius free and premium builds,
    WordPress.org). The digest is SHA-256 over every directory, every file's path and size, and the
    content of each top-level `.php` file, prefixed with `digest_version`.

    `want` names folder versions the partner saw on its own sites that this list lacks (`dir@version`,
    comma-separated, at most 200). They are queued and looked up at our sources by our hourly sweep,
    never during this request; `queued` counts the new ones. Requires a partner key holding
    `partner.plugins`. Rate-limited.

    Args:
        want (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerOwnPluginBuilds]
    """

    kwargs = _get_kwargs(
        want=want,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    want: str | Unset = UNSET,
) -> Error | PartnerOwnPluginBuilds | None:
    """Every published build of our WordPress plugins, by tree digest.

     For a partner platform (V1) that exempts our own plugins from its customers' file and disk
    allowances (owner ruling 2026-10-01): a plugin folder is exempt only when its tree digest equals the
    digest of a build we published (our release channel, Freemius free and premium builds,
    WordPress.org). The digest is SHA-256 over every directory, every file's path and size, and the
    content of each top-level `.php` file, prefixed with `digest_version`.

    `want` names folder versions the partner saw on its own sites that this list lacks (`dir@version`,
    comma-separated, at most 200). They are queued and looked up at our sources by our hourly sweep,
    never during this request; `queued` counts the new ones. Requires a partner key holding
    `partner.plugins`. Rate-limited.

    Args:
        want (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerOwnPluginBuilds
    """

    return (
        await asyncio_detailed(
            client=client,
            want=want,
        )
    ).parsed
