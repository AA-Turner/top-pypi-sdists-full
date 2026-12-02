from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.download_partner_licensed_plugin_package_plugin import DownloadPartnerLicensedPluginPackagePlugin
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    plugin: DownloadPartnerLicensedPluginPackagePlugin,
    version: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/licensed-plugin-packages/{plugin}/{version}".format(
            plugin=quote(str(plugin), safe=""),
            version=quote(str(version), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
    plugin: DownloadPartnerLicensedPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The licensed build of a proven plugin version (first-party partner only).

     The licensed (Freemius premium) zip of the plugin version that `listPartnerProvenPluginReleases`
    lists as `edition: licensed`, served with its SHA-256 in `X-Zinn-Package-SHA256`. It is for our own
    staff product sites on V1, which run the licensed builds. It needs a partner key holding
    `partner.plugins` on a first-party programme, and is never a bearer URL. A plugin that is not a
    licensed edition, a partner that is not first-party, and a version whose free build is not the
    newest proven, unhalted one all get the same `404`. A proven version whose bytes cannot be fetched
    from upstream right now is `503` with `Retry-After`: retry later, it is not a verdict on the
    version. Rate-limited.

    Args:
        plugin (DownloadPartnerLicensedPluginPackagePlugin):
        version (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        plugin=plugin,
        version=version,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plugin: DownloadPartnerLicensedPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The licensed build of a proven plugin version (first-party partner only).

     The licensed (Freemius premium) zip of the plugin version that `listPartnerProvenPluginReleases`
    lists as `edition: licensed`, served with its SHA-256 in `X-Zinn-Package-SHA256`. It is for our own
    staff product sites on V1, which run the licensed builds. It needs a partner key holding
    `partner.plugins` on a first-party programme, and is never a bearer URL. A plugin that is not a
    licensed edition, a partner that is not first-party, and a version whose free build is not the
    newest proven, unhalted one all get the same `404`. A proven version whose bytes cannot be fetched
    from upstream right now is `503` with `Retry-After`: retry later, it is not a verdict on the
    version. Rate-limited.

    Args:
        plugin (DownloadPartnerLicensedPluginPackagePlugin):
        version (str):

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
    ).parsed


async def asyncio_detailed(
    plugin: DownloadPartnerLicensedPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """The licensed build of a proven plugin version (first-party partner only).

     The licensed (Freemius premium) zip of the plugin version that `listPartnerProvenPluginReleases`
    lists as `edition: licensed`, served with its SHA-256 in `X-Zinn-Package-SHA256`. It is for our own
    staff product sites on V1, which run the licensed builds. It needs a partner key holding
    `partner.plugins` on a first-party programme, and is never a bearer URL. A plugin that is not a
    licensed edition, a partner that is not first-party, and a version whose free build is not the
    newest proven, unhalted one all get the same `404`. A proven version whose bytes cannot be fetched
    from upstream right now is `503` with `Retry-After`: retry later, it is not a verdict on the
    version. Rate-limited.

    Args:
        plugin (DownloadPartnerLicensedPluginPackagePlugin):
        version (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        plugin=plugin,
        version=version,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plugin: DownloadPartnerLicensedPluginPackagePlugin,
    version: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | None:
    """The licensed build of a proven plugin version (first-party partner only).

     The licensed (Freemius premium) zip of the plugin version that `listPartnerProvenPluginReleases`
    lists as `edition: licensed`, served with its SHA-256 in `X-Zinn-Package-SHA256`. It is for our own
    staff product sites on V1, which run the licensed builds. It needs a partner key holding
    `partner.plugins` on a first-party programme, and is never a bearer URL. A plugin that is not a
    licensed edition, a partner that is not first-party, and a version whose free build is not the
    newest proven, unhalted one all get the same `404`. A proven version whose bytes cannot be fetched
    from upstream right now is `503` with `Retry-After`: retry later, it is not a verdict on the
    version. Rate-limited.

    Args:
        plugin (DownloadPartnerLicensedPluginPackagePlugin):
        version (str):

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
        )
    ).parsed
