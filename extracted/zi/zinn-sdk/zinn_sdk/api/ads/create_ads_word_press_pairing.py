from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_word_press_pairing_body import CreateAdsWordPressPairingBody
from ...models.create_ads_word_press_pairing_response_201 import CreateAdsWordPressPairingResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateAdsWordPressPairingBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/wordpress/sites",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsWordPressPairingResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsWordPressPairingResponse201.from_dict(response.json())

        return response_201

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateAdsWordPressPairingResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsWordPressPairingBody | Unset = UNSET,
) -> Response[CreateAdsWordPressPairingResponse201 | Error]:
    """Make a one-time code that connects a WordPress site with the Zinn® Ads plugin.

     Gated on `ads.manage`; audit action `ads.wordpress_pairing_created`. The `code` is shown ONCE (only
    its SHA-256 hash is stored) and is valid for 30 minutes. The customer pastes it into the plugin's
    settings page; the plugin redeems it at `claimAdsWordPressSite`.

    Args:
        body (CreateAdsWordPressPairingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsWordPressPairingResponse201 | Error]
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
    body: CreateAdsWordPressPairingBody | Unset = UNSET,
) -> CreateAdsWordPressPairingResponse201 | Error | None:
    """Make a one-time code that connects a WordPress site with the Zinn® Ads plugin.

     Gated on `ads.manage`; audit action `ads.wordpress_pairing_created`. The `code` is shown ONCE (only
    its SHA-256 hash is stored) and is valid for 30 minutes. The customer pastes it into the plugin's
    settings page; the plugin redeems it at `claimAdsWordPressSite`.

    Args:
        body (CreateAdsWordPressPairingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsWordPressPairingResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsWordPressPairingBody | Unset = UNSET,
) -> Response[CreateAdsWordPressPairingResponse201 | Error]:
    """Make a one-time code that connects a WordPress site with the Zinn® Ads plugin.

     Gated on `ads.manage`; audit action `ads.wordpress_pairing_created`. The `code` is shown ONCE (only
    its SHA-256 hash is stored) and is valid for 30 minutes. The customer pastes it into the plugin's
    settings page; the plugin redeems it at `claimAdsWordPressSite`.

    Args:
        body (CreateAdsWordPressPairingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsWordPressPairingResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsWordPressPairingBody | Unset = UNSET,
) -> CreateAdsWordPressPairingResponse201 | Error | None:
    """Make a one-time code that connects a WordPress site with the Zinn® Ads plugin.

     Gated on `ads.manage`; audit action `ads.wordpress_pairing_created`. The `code` is shown ONCE (only
    its SHA-256 hash is stored) and is valid for 30 minutes. The customer pastes it into the plugin's
    settings page; the plugin redeems it at `claimAdsWordPressSite`.

    Args:
        body (CreateAdsWordPressPairingBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsWordPressPairingResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
