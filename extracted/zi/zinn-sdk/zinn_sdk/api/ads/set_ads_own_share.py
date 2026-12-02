from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_own_share import AdsOwnShare
from ...models.error import Error
from ...models.set_ads_own_share_body import SetAdsOwnShareBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetAdsOwnShareBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/own-share",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsOwnShare | Error | None:
    if response.status_code == 200:
        response_200 = AdsOwnShare.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsOwnShare | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsOwnShareBody,
) -> Response[AdsOwnShare | Error]:
    """Turn sharing across this company's own accounts on or off, and choose the mode.

     Gated on `ads.manage`; audit action `ads.own_share_set`. `share_learning: false` stops this org's
    accounts giving or receiving. `share_mode` `approve` (default: every shared change waits for a
    person through the change gate) or `auto` (applied, metered, Undo kept). A rejected shared change is
    never offered again.

    Args:
        body (SetAdsOwnShareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOwnShare | Error]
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
    body: SetAdsOwnShareBody,
) -> AdsOwnShare | Error | None:
    """Turn sharing across this company's own accounts on or off, and choose the mode.

     Gated on `ads.manage`; audit action `ads.own_share_set`. `share_learning: false` stops this org's
    accounts giving or receiving. `share_mode` `approve` (default: every shared change waits for a
    person through the change gate) or `auto` (applied, metered, Undo kept). A rejected shared change is
    never offered again.

    Args:
        body (SetAdsOwnShareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOwnShare | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsOwnShareBody,
) -> Response[AdsOwnShare | Error]:
    """Turn sharing across this company's own accounts on or off, and choose the mode.

     Gated on `ads.manage`; audit action `ads.own_share_set`. `share_learning: false` stops this org's
    accounts giving or receiving. `share_mode` `approve` (default: every shared change waits for a
    person through the change gate) or `auto` (applied, metered, Undo kept). A rejected shared change is
    never offered again.

    Args:
        body (SetAdsOwnShareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsOwnShare | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsOwnShareBody,
) -> AdsOwnShare | Error | None:
    """Turn sharing across this company's own accounts on or off, and choose the mode.

     Gated on `ads.manage`; audit action `ads.own_share_set`. `share_learning: false` stops this org's
    accounts giving or receiving. `share_mode` `approve` (default: every shared change waits for a
    person through the change gate) or `auto` (applied, metered, Undo kept). A rejected shared change is
    never offered again.

    Args:
        body (SetAdsOwnShareBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsOwnShare | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
