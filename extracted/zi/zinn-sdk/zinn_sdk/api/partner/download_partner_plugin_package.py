from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.download_partner_plugin_package_plugin import DownloadPartnerPluginPackagePlugin
from ...models.error import Error
from ...types import UNSET, Response


def _get_kwargs(
    plugin: DownloadPartnerPluginPackagePlugin,
    version: str,
    *,
    exp: int,
    sig: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["exp"] = exp

    params["sig"] = sig

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/plugin-packages/{plugin}/{version}".format(
            plugin=quote(str(plugin), safe=""),
            version=quote(str(version), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    plugin: DownloadPartnerPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
    exp: int,
    sig: str,
) -> Response[Error]:
    """The zip of a proven plugin version, as `zip_url` names it.

     The installable free zip of one version `listPartnerProvenPluginReleases` lists, served from our own
    host with its SHA-256 in `X-Zinn-Package-SHA256`. No credentials: the grant is the `exp` and `sig`
    in the URL, bound to this plugin and version. A version that is not proven (or is halted), an
    expired or forged grant, and an unknown plugin are all the same `404`. A proven version whose bytes
    cannot be fetched from upstream right now is `503` with `Retry-After`: retry later, it is not a
    verdict on the version.

    Args:
        plugin (DownloadPartnerPluginPackagePlugin):
        version (str):
        exp (int):
        sig (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        plugin=plugin,
        version=version,
        exp=exp,
        sig=sig,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plugin: DownloadPartnerPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
    exp: int,
    sig: str,
) -> Error | None:
    """The zip of a proven plugin version, as `zip_url` names it.

     The installable free zip of one version `listPartnerProvenPluginReleases` lists, served from our own
    host with its SHA-256 in `X-Zinn-Package-SHA256`. No credentials: the grant is the `exp` and `sig`
    in the URL, bound to this plugin and version. A version that is not proven (or is halted), an
    expired or forged grant, and an unknown plugin are all the same `404`. A proven version whose bytes
    cannot be fetched from upstream right now is `503` with `Retry-After`: retry later, it is not a
    verdict on the version.

    Args:
        plugin (DownloadPartnerPluginPackagePlugin):
        version (str):
        exp (int):
        sig (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        plugin=plugin,
        version=version,
        client=client,
        exp=exp,
        sig=sig,
    ).parsed


async def asyncio_detailed(
    plugin: DownloadPartnerPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
    exp: int,
    sig: str,
) -> Response[Error]:
    """The zip of a proven plugin version, as `zip_url` names it.

     The installable free zip of one version `listPartnerProvenPluginReleases` lists, served from our own
    host with its SHA-256 in `X-Zinn-Package-SHA256`. No credentials: the grant is the `exp` and `sig`
    in the URL, bound to this plugin and version. A version that is not proven (or is halted), an
    expired or forged grant, and an unknown plugin are all the same `404`. A proven version whose bytes
    cannot be fetched from upstream right now is `503` with `Retry-After`: retry later, it is not a
    verdict on the version.

    Args:
        plugin (DownloadPartnerPluginPackagePlugin):
        version (str):
        exp (int):
        sig (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        plugin=plugin,
        version=version,
        exp=exp,
        sig=sig,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plugin: DownloadPartnerPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
    exp: int,
    sig: str,
) -> Error | None:
    """The zip of a proven plugin version, as `zip_url` names it.

     The installable free zip of one version `listPartnerProvenPluginReleases` lists, served from our own
    host with its SHA-256 in `X-Zinn-Package-SHA256`. No credentials: the grant is the `exp` and `sig`
    in the URL, bound to this plugin and version. A version that is not proven (or is halted), an
    expired or forged grant, and an unknown plugin are all the same `404`. A proven version whose bytes
    cannot be fetched from upstream right now is `503` with `Retry-After`: retry later, it is not a
    verdict on the version.

    Args:
        plugin (DownloadPartnerPluginPackagePlugin):
        version (str):
        exp (int):
        sig (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            plugin=plugin,
            version=version,
            client=client,
            exp=exp,
            sig=sig,
        )
    ).parsed
