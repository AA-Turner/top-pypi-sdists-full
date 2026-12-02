from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_offer import AdminOffer
from ...models.admin_offer_write import AdminOfferWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    offer_id: UUID,
    *,
    body: AdminOfferWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/offers/{offer_id}".format(
            offer_id=quote(str(offer_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminOffer | Error | None:
    if response.status_code == 200:
        response_200 = AdminOffer.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdminOffer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> Response[AdminOffer | Error]:
    """Edit an offer, or switch it on and off (staff).

     ⚖️ The *"siple on off swithc"* is `is_active` and nothing else — a partial update carrying only that
    field is the common case and is the whole feature.

    Copy is re-registered for translation on every edit. That is idempotent on unchanged text (nothing
    is marked stale, no job is queued), so flipping the switch costs nothing and a wording change cannot
    be missed. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOffer | Error]
    """

    kwargs = _get_kwargs(
        offer_id=offer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> AdminOffer | Error | None:
    """Edit an offer, or switch it on and off (staff).

     ⚖️ The *"siple on off swithc"* is `is_active` and nothing else — a partial update carrying only that
    field is the common case and is the whole feature.

    Copy is re-registered for translation on every edit. That is idempotent on unchanged text (nothing
    is marked stale, no job is queued), so flipping the switch costs nothing and a wording change cannot
    be missed. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOffer | Error
    """

    return sync_detailed(
        offer_id=offer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> Response[AdminOffer | Error]:
    """Edit an offer, or switch it on and off (staff).

     ⚖️ The *"siple on off swithc"* is `is_active` and nothing else — a partial update carrying only that
    field is the common case and is the whole feature.

    Copy is re-registered for translation on every edit. That is idempotent on unchanged text (nothing
    is marked stale, no job is queued), so flipping the switch costs nothing and a wording change cannot
    be missed. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOffer | Error]
    """

    kwargs = _get_kwargs(
        offer_id=offer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    offer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> AdminOffer | Error | None:
    """Edit an offer, or switch it on and off (staff).

     ⚖️ The *"siple on off swithc"* is `is_active` and nothing else — a partial update carrying only that
    field is the common case and is the whole feature.

    Copy is re-registered for translation on every edit. That is idempotent on unchanged text (nothing
    is marked stale, no job is queued), so flipping the switch costs nothing and a wording change cannot
    be missed. Requires `notices.manage`.

    Args:
        offer_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOffer | Error
    """

    return (
        await asyncio_detailed(
            offer_id=offer_id,
            client=client,
            body=body,
        )
    ).parsed
