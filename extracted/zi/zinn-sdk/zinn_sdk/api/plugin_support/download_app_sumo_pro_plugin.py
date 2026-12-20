from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.download_app_sumo_pro_plugin_slug import DownloadAppSumoProPluginSlug
from ...types import UNSET, Response


def _get_kwargs(
    slug: DownloadAppSumoProPluginSlug,
    *,
    t: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["t"] = t

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/appsumo/download/{slug}".format(
            slug=quote(str(slug), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | str | None:
    if response.status_code == 302:
        response_302 = cast(Any, None)
        return response_302

    if response.status_code == 403:
        response_403 = response.text
        return response_403

    if response.status_code == 404:
        response_404 = response.text
        return response_404

    if response.status_code == 503:
        response_503 = response.text
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: DownloadAppSumoProPluginSlug,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Response[Any | str]:
    """Download one Pro plugin of the AppSumo plugin pack (redirect to a fresh zip link).

     The AppSumo welcome page (`redeemAppSumoLicence`) lists one link per Pro plugin, each with a token
    signed over the licence and the plugin, valid for 7 days. With a valid token and a licence that is
    still active, answers `302` to a short-lived link to the latest Pro zip (never streamed through the
    API). Unauthenticated by design: the token is the proof of purchase. `404` (HTML page) for a bad,
    expired or other-plugin token, `403` when the licence is no longer active, `503` when the plugin
    store cannot be reached.

    Args:
        slug (DownloadAppSumoProPluginSlug):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        slug=slug,
        t=t,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: DownloadAppSumoProPluginSlug,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Any | str | None:
    """Download one Pro plugin of the AppSumo plugin pack (redirect to a fresh zip link).

     The AppSumo welcome page (`redeemAppSumoLicence`) lists one link per Pro plugin, each with a token
    signed over the licence and the plugin, valid for 7 days. With a valid token and a licence that is
    still active, answers `302` to a short-lived link to the latest Pro zip (never streamed through the
    API). Unauthenticated by design: the token is the proof of purchase. `404` (HTML page) for a bad,
    expired or other-plugin token, `403` when the licence is no longer active, `503` when the plugin
    store cannot be reached.

    Args:
        slug (DownloadAppSumoProPluginSlug):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return sync_detailed(
        slug=slug,
        client=client,
        t=t,
    ).parsed


async def asyncio_detailed(
    slug: DownloadAppSumoProPluginSlug,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Response[Any | str]:
    """Download one Pro plugin of the AppSumo plugin pack (redirect to a fresh zip link).

     The AppSumo welcome page (`redeemAppSumoLicence`) lists one link per Pro plugin, each with a token
    signed over the licence and the plugin, valid for 7 days. With a valid token and a licence that is
    still active, answers `302` to a short-lived link to the latest Pro zip (never streamed through the
    API). Unauthenticated by design: the token is the proof of purchase. `404` (HTML page) for a bad,
    expired or other-plugin token, `403` when the licence is no longer active, `503` when the plugin
    store cannot be reached.

    Args:
        slug (DownloadAppSumoProPluginSlug):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        slug=slug,
        t=t,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: DownloadAppSumoProPluginSlug,
    *,
    client: AuthenticatedClient | Client,
    t: str,
) -> Any | str | None:
    """Download one Pro plugin of the AppSumo plugin pack (redirect to a fresh zip link).

     The AppSumo welcome page (`redeemAppSumoLicence`) lists one link per Pro plugin, each with a token
    signed over the licence and the plugin, valid for 7 days. With a valid token and a licence that is
    still active, answers `302` to a short-lived link to the latest Pro zip (never streamed through the
    API). Unauthenticated by design: the token is the proof of purchase. `404` (HTML page) for a bad,
    expired or other-plugin token, `403` when the licence is no longer active, `503` when the plugin
    store cannot be reached.

    Args:
        slug (DownloadAppSumoProPluginSlug):
        t (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            t=t,
        )
    ).parsed
