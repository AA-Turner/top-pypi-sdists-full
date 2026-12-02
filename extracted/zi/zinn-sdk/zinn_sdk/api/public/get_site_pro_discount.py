from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_pro_discount import SiteProDiscount
from ...models.site_pro_discount_request import SiteProDiscountRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteProDiscountRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wp/pro-discount/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteProDiscount | None:
    if response.status_code == 200:
        response_200 = SiteProDiscount.from_dict(response.json())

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
) -> Response[Error | SiteProDiscount]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteProDiscountRequest,
) -> Response[Error | SiteProDiscount]:
    """The hosting-customer Pro discount, asked for from a hosted site's wp-admin.

     Called by a Zinn® free plugin's upgrade card on a WordPress site we host, not by a person. `action:
    status` says whether the site's owner qualifies and returns a live code if one exists, without
    creating anything; `action: issue` returns the owner's code, creating it if needed. It is the SAME
    code the owner sees in the dashboard — one per customer per Pro plugin, whichever door they use.

    Authenticated by the site's own secret, exactly as `getSitePanel`: `X-Zinn-Cache-Signature:
    sha256=HMAC(timestamp + "\\n" + body)` keyed with the site's `ZINN_UPDATE_SECRET`, and the response
    is signed back in `X-Zinn-Signature` over the request's timestamp and the response body. Anything
    unauthenticated, stale, unknown or deleted is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProDiscountRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProDiscount]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteProDiscountRequest,
) -> Error | SiteProDiscount | None:
    """The hosting-customer Pro discount, asked for from a hosted site's wp-admin.

     Called by a Zinn® free plugin's upgrade card on a WordPress site we host, not by a person. `action:
    status` says whether the site's owner qualifies and returns a live code if one exists, without
    creating anything; `action: issue` returns the owner's code, creating it if needed. It is the SAME
    code the owner sees in the dashboard — one per customer per Pro plugin, whichever door they use.

    Authenticated by the site's own secret, exactly as `getSitePanel`: `X-Zinn-Cache-Signature:
    sha256=HMAC(timestamp + "\\n" + body)` keyed with the site's `ZINN_UPDATE_SECRET`, and the response
    is signed back in `X-Zinn-Signature` over the request's timestamp and the response body. Anything
    unauthenticated, stale, unknown or deleted is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProDiscountRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProDiscount
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteProDiscountRequest,
) -> Response[Error | SiteProDiscount]:
    """The hosting-customer Pro discount, asked for from a hosted site's wp-admin.

     Called by a Zinn® free plugin's upgrade card on a WordPress site we host, not by a person. `action:
    status` says whether the site's owner qualifies and returns a live code if one exists, without
    creating anything; `action: issue` returns the owner's code, creating it if needed. It is the SAME
    code the owner sees in the dashboard — one per customer per Pro plugin, whichever door they use.

    Authenticated by the site's own secret, exactly as `getSitePanel`: `X-Zinn-Cache-Signature:
    sha256=HMAC(timestamp + "\\n" + body)` keyed with the site's `ZINN_UPDATE_SECRET`, and the response
    is signed back in `X-Zinn-Signature` over the request's timestamp and the response body. Anything
    unauthenticated, stale, unknown or deleted is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProDiscountRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProDiscount]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteProDiscountRequest,
) -> Error | SiteProDiscount | None:
    """The hosting-customer Pro discount, asked for from a hosted site's wp-admin.

     Called by a Zinn® free plugin's upgrade card on a WordPress site we host, not by a person. `action:
    status` says whether the site's owner qualifies and returns a live code if one exists, without
    creating anything; `action: issue` returns the owner's code, creating it if needed. It is the SAME
    code the owner sees in the dashboard — one per customer per Pro plugin, whichever door they use.

    Authenticated by the site's own secret, exactly as `getSitePanel`: `X-Zinn-Cache-Signature:
    sha256=HMAC(timestamp + "\\n" + body)` keyed with the site's `ZINN_UPDATE_SECRET`, and the response
    is signed back in `X-Zinn-Signature` over the request's timestamp and the response body. Anything
    unauthenticated, stale, unknown or deleted is a `404`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteProDiscountRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProDiscount
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
