from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.claim_ads_word_press_site_body import ClaimAdsWordPressSiteBody
from ...models.claim_ads_word_press_site_response_201 import ClaimAdsWordPressSiteResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ClaimAdsWordPressSiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads-wordpress/claim",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClaimAdsWordPressSiteResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = ClaimAdsWordPressSiteResponse201.from_dict(response.json())

        return response_201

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
) -> Response[ClaimAdsWordPressSiteResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimAdsWordPressSiteBody,
) -> Response[ClaimAdsWordPressSiteResponse201 | Error]:
    """The Zinn® Ads plugin exchanges a one-time code for its site token.

     ⛔ **No authentication** — the one-time code is the whole authorisation (docs/1006 §102). Unknown,
    used and expired codes are one answer (422 `codeInvalid`). The `token` is returned ONCE; we keep
    only its SHA-256 hash. Re-connecting a host that is already connected retires its old token in the
    same step. Audit action `ads.wordpress_site_connected`.

    Args:
        body (ClaimAdsWordPressSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimAdsWordPressSiteResponse201 | Error]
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
    body: ClaimAdsWordPressSiteBody,
) -> ClaimAdsWordPressSiteResponse201 | Error | None:
    """The Zinn® Ads plugin exchanges a one-time code for its site token.

     ⛔ **No authentication** — the one-time code is the whole authorisation (docs/1006 §102). Unknown,
    used and expired codes are one answer (422 `codeInvalid`). The `token` is returned ONCE; we keep
    only its SHA-256 hash. Re-connecting a host that is already connected retires its old token in the
    same step. Audit action `ads.wordpress_site_connected`.

    Args:
        body (ClaimAdsWordPressSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimAdsWordPressSiteResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimAdsWordPressSiteBody,
) -> Response[ClaimAdsWordPressSiteResponse201 | Error]:
    """The Zinn® Ads plugin exchanges a one-time code for its site token.

     ⛔ **No authentication** — the one-time code is the whole authorisation (docs/1006 §102). Unknown,
    used and expired codes are one answer (422 `codeInvalid`). The `token` is returned ONCE; we keep
    only its SHA-256 hash. Re-connecting a host that is already connected retires its old token in the
    same step. Audit action `ads.wordpress_site_connected`.

    Args:
        body (ClaimAdsWordPressSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClaimAdsWordPressSiteResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimAdsWordPressSiteBody,
) -> ClaimAdsWordPressSiteResponse201 | Error | None:
    """The Zinn® Ads plugin exchanges a one-time code for its site token.

     ⛔ **No authentication** — the one-time code is the whole authorisation (docs/1006 §102). Unknown,
    used and expired codes are one answer (422 `codeInvalid`). The `token` is returned ONCE; we keep
    only its SHA-256 hash. Re-connecting a host that is already connected retires its old token in the
    same step. Audit action `ads.wordpress_site_connected`.

    Args:
        body (ClaimAdsWordPressSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClaimAdsWordPressSiteResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
