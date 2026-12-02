from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_own_vps_quote import SiteOwnVpsQuote
from ...models.site_own_vps_quote_request import SiteOwnVpsQuoteRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteOwnVpsQuoteRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/own-vps/quote".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteOwnVpsQuote | None:
    if response.status_code == 201:
        response_201 = SiteOwnVpsQuote.from_dict(response.json())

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
) -> Response[Error | SiteOwnVpsQuote]:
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
    body: SiteOwnVpsQuoteRequest,
) -> Response[Error | SiteOwnVpsQuote]:
    """Build the one basket that moves a website onto the customer's own server.

     Creates an OPEN basket with exactly one line — the server (`compute_server`, the chosen size and
    location, built from the fleet's worker image, marked with the site) — and returns it. Nothing is
    charged: the customer pays the basket (`cart_id`) through the ordinary checkout, which asks every
    rule again and refuses it while the move cannot be enrolled. Refused with `422` while the offer is
    off for the organization, or for any reason `getSiteOwnVps` names. Requires `sites.view` and
    `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteOwnVpsQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOwnVpsQuote]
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
    body: SiteOwnVpsQuoteRequest,
) -> Error | SiteOwnVpsQuote | None:
    """Build the one basket that moves a website onto the customer's own server.

     Creates an OPEN basket with exactly one line — the server (`compute_server`, the chosen size and
    location, built from the fleet's worker image, marked with the site) — and returns it. Nothing is
    charged: the customer pays the basket (`cart_id`) through the ordinary checkout, which asks every
    rule again and refuses it while the move cannot be enrolled. Refused with `422` while the offer is
    off for the organization, or for any reason `getSiteOwnVps` names. Requires `sites.view` and
    `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteOwnVpsQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOwnVpsQuote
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
    body: SiteOwnVpsQuoteRequest,
) -> Response[Error | SiteOwnVpsQuote]:
    """Build the one basket that moves a website onto the customer's own server.

     Creates an OPEN basket with exactly one line — the server (`compute_server`, the chosen size and
    location, built from the fleet's worker image, marked with the site) — and returns it. Nothing is
    charged: the customer pays the basket (`cart_id`) through the ordinary checkout, which asks every
    rule again and refuses it while the move cannot be enrolled. Refused with `422` while the offer is
    off for the organization, or for any reason `getSiteOwnVps` names. Requires `sites.view` and
    `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteOwnVpsQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOwnVpsQuote]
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
    body: SiteOwnVpsQuoteRequest,
) -> Error | SiteOwnVpsQuote | None:
    """Build the one basket that moves a website onto the customer's own server.

     Creates an OPEN basket with exactly one line — the server (`compute_server`, the chosen size and
    location, built from the fleet's worker image, marked with the site) — and returns it. Nothing is
    charged: the customer pays the basket (`cart_id`) through the ordinary checkout, which asks every
    rule again and refuses it while the move cannot be enrolled. Refused with `422` while the offer is
    off for the organization, or for any reason `getSiteOwnVps` names. Requires `sites.view` and
    `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteOwnVpsQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOwnVpsQuote
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
