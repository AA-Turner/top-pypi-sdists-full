from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_branding_by_panel_hostname_response_200 import GetBrandingByPanelHostnameResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    hostname: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hostname"] = hostname

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/branding/by-panel-hostname",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetBrandingByPanelHostnameResponse200 | None:
    if response.status_code == 200:
        response_200 = GetBrandingByPanelHostnameResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetBrandingByPanelHostnameResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    hostname: str,
) -> Response[Error | GetBrandingByPanelHostnameResponse200]:
    """The brand served on one panel hostname.

     The brand behind a reseller's own panel address.

    ⛔ **Unauthenticated, deliberately, and this is the only endpoint on the API where that is the right
    answer.** Its caller is the edge Worker rendering a *maintenance page* — which by definition runs
    when the panel behind it is unreachable, quite possibly because the engine is having a bad time. A
    credential to fetch would be one more thing to go wrong on the error path, and the Worker has nobody
    to authenticate as.

    ⭐ It discloses nothing new: it answers **only for a hostname that is already actively serving that
    brand's panel**, so everything in the payload is on the screen of anyone who types that address. An
    unknown or inactive hostname is a `404` with no detail, so it is not an oracle for "which of these
    domains is a Zinn® customer".

    Args:
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetBrandingByPanelHostnameResponse200]
    """

    kwargs = _get_kwargs(
        hostname=hostname,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    hostname: str,
) -> Error | GetBrandingByPanelHostnameResponse200 | None:
    """The brand served on one panel hostname.

     The brand behind a reseller's own panel address.

    ⛔ **Unauthenticated, deliberately, and this is the only endpoint on the API where that is the right
    answer.** Its caller is the edge Worker rendering a *maintenance page* — which by definition runs
    when the panel behind it is unreachable, quite possibly because the engine is having a bad time. A
    credential to fetch would be one more thing to go wrong on the error path, and the Worker has nobody
    to authenticate as.

    ⭐ It discloses nothing new: it answers **only for a hostname that is already actively serving that
    brand's panel**, so everything in the payload is on the screen of anyone who types that address. An
    unknown or inactive hostname is a `404` with no detail, so it is not an oracle for "which of these
    domains is a Zinn® customer".

    Args:
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetBrandingByPanelHostnameResponse200
    """

    return sync_detailed(
        client=client,
        hostname=hostname,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    hostname: str,
) -> Response[Error | GetBrandingByPanelHostnameResponse200]:
    """The brand served on one panel hostname.

     The brand behind a reseller's own panel address.

    ⛔ **Unauthenticated, deliberately, and this is the only endpoint on the API where that is the right
    answer.** Its caller is the edge Worker rendering a *maintenance page* — which by definition runs
    when the panel behind it is unreachable, quite possibly because the engine is having a bad time. A
    credential to fetch would be one more thing to go wrong on the error path, and the Worker has nobody
    to authenticate as.

    ⭐ It discloses nothing new: it answers **only for a hostname that is already actively serving that
    brand's panel**, so everything in the payload is on the screen of anyone who types that address. An
    unknown or inactive hostname is a `404` with no detail, so it is not an oracle for "which of these
    domains is a Zinn® customer".

    Args:
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetBrandingByPanelHostnameResponse200]
    """

    kwargs = _get_kwargs(
        hostname=hostname,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    hostname: str,
) -> Error | GetBrandingByPanelHostnameResponse200 | None:
    """The brand served on one panel hostname.

     The brand behind a reseller's own panel address.

    ⛔ **Unauthenticated, deliberately, and this is the only endpoint on the API where that is the right
    answer.** Its caller is the edge Worker rendering a *maintenance page* — which by definition runs
    when the panel behind it is unreachable, quite possibly because the engine is having a bad time. A
    credential to fetch would be one more thing to go wrong on the error path, and the Worker has nobody
    to authenticate as.

    ⭐ It discloses nothing new: it answers **only for a hostname that is already actively serving that
    brand's panel**, so everything in the payload is on the screen of anyone who types that address. An
    unknown or inactive hostname is a `404` with no detail, so it is not an oracle for "which of these
    domains is a Zinn® customer".

    Args:
        hostname (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetBrandingByPanelHostnameResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            hostname=hostname,
        )
    ).parsed
