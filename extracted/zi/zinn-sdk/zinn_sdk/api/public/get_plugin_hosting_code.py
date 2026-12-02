from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_hosting_code_answer import PluginHostingCodeAnswer
from ...models.plugin_hosting_code_request import PluginHostingCodeRequest
from ...types import Response


def _get_kwargs(
    *,
    body: PluginHostingCodeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wp/hosting-code",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginHostingCodeAnswer | None:
    if response.status_code == 200:
        response_200 = PluginHostingCodeAnswer.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PluginHostingCodeAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginHostingCodeRequest,
) -> Response[Error | PluginHostingCodeAnswer]:
    """A plugin licence holder's hosting code, asked for from the plugin's wp-admin card.

     Called by a Zinn® plugin's wp-admin card (Page Builder Sandwich, Tranzly, Zinn® SEO), from inside
    the site, with the licence id and the licence holder's e-mail address that the plugin's licensing
    SDK holds. The code is returned only when that licence belongs to a buyer with that address;
    otherwise `offer` is `null`. Nothing is created here: codes are issued in the background for every
    paid licence holder.

    No credentials are needed because the code is useless to anyone else: checkout accepts it only for
    an account signed in with the same e-mail address. Rate limited per IP.

    Args:
        body (PluginHostingCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginHostingCodeAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PluginHostingCodeRequest,
) -> Error | PluginHostingCodeAnswer | None:
    """A plugin licence holder's hosting code, asked for from the plugin's wp-admin card.

     Called by a Zinn® plugin's wp-admin card (Page Builder Sandwich, Tranzly, Zinn® SEO), from inside
    the site, with the licence id and the licence holder's e-mail address that the plugin's licensing
    SDK holds. The code is returned only when that licence belongs to a buyer with that address;
    otherwise `offer` is `null`. Nothing is created here: codes are issued in the background for every
    paid licence holder.

    No credentials are needed because the code is useless to anyone else: checkout accepts it only for
    an account signed in with the same e-mail address. Rate limited per IP.

    Args:
        body (PluginHostingCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginHostingCodeAnswer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginHostingCodeRequest,
) -> Response[Error | PluginHostingCodeAnswer]:
    """A plugin licence holder's hosting code, asked for from the plugin's wp-admin card.

     Called by a Zinn® plugin's wp-admin card (Page Builder Sandwich, Tranzly, Zinn® SEO), from inside
    the site, with the licence id and the licence holder's e-mail address that the plugin's licensing
    SDK holds. The code is returned only when that licence belongs to a buyer with that address;
    otherwise `offer` is `null`. Nothing is created here: codes are issued in the background for every
    paid licence holder.

    No credentials are needed because the code is useless to anyone else: checkout accepts it only for
    an account signed in with the same e-mail address. Rate limited per IP.

    Args:
        body (PluginHostingCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginHostingCodeAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PluginHostingCodeRequest,
) -> Error | PluginHostingCodeAnswer | None:
    """A plugin licence holder's hosting code, asked for from the plugin's wp-admin card.

     Called by a Zinn® plugin's wp-admin card (Page Builder Sandwich, Tranzly, Zinn® SEO), from inside
    the site, with the licence id and the licence holder's e-mail address that the plugin's licensing
    SDK holds. The code is returned only when that licence belongs to a buyer with that address;
    otherwise `offer` is `null`. Nothing is created here: codes are issued in the background for every
    paid licence holder.

    No credentials are needed because the code is useless to anyone else: checkout accepts it only for
    an account signed in with the same e-mail address. Rate limited per IP.

    Args:
        body (PluginHostingCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginHostingCodeAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
