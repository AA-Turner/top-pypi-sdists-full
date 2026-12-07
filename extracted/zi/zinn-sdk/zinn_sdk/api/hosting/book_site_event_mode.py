from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.book_site_event_mode_body import BookSiteEventModeBody
from ...models.error import Error
from ...models.site_event_mode import SiteEventMode
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: BookSiteEventModeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/event-mode".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteEventMode | None:
    if response.status_code == 201:
        response_201 = SiteEventMode.from_dict(response.json())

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
) -> Response[Error | SiteEventMode]:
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
    body: BookSiteEventModeBody,
) -> Response[Error | SiteEventMode]:
    """Book an event mode window now or for a scheduled start.

     Books the window `code` starting at `starts_at` (omitted or past = now; at most 365 days ahead). The
    slot is held first, so a server with no room for the window at that time is refused before anything
    is charged; then the window is bought as the extra of the same code (wallet credit first, then the
    saved method on `gateway`), VAT and invoice included. A website that already holds a live window, a
    website that is not live or not on our servers, an account not in good standing (§2.46), a bad
    start, a full server or a declined charge is `422` with a `refusal.eventMode.*` key and the slot is
    released; a missing payment method is `422 PAYMENT_METHOD_REQUIRED` with the payment step, and the
    slot is kept for that payment. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteEventModeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventMode]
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
    body: BookSiteEventModeBody,
) -> Error | SiteEventMode | None:
    """Book an event mode window now or for a scheduled start.

     Books the window `code` starting at `starts_at` (omitted or past = now; at most 365 days ahead). The
    slot is held first, so a server with no room for the window at that time is refused before anything
    is charged; then the window is bought as the extra of the same code (wallet credit first, then the
    saved method on `gateway`), VAT and invoice included. A website that already holds a live window, a
    website that is not live or not on our servers, an account not in good standing (§2.46), a bad
    start, a full server or a declined charge is `422` with a `refusal.eventMode.*` key and the slot is
    released; a missing payment method is `422 PAYMENT_METHOD_REQUIRED` with the payment step, and the
    slot is kept for that payment. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteEventModeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventMode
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
    body: BookSiteEventModeBody,
) -> Response[Error | SiteEventMode]:
    """Book an event mode window now or for a scheduled start.

     Books the window `code` starting at `starts_at` (omitted or past = now; at most 365 days ahead). The
    slot is held first, so a server with no room for the window at that time is refused before anything
    is charged; then the window is bought as the extra of the same code (wallet credit first, then the
    saved method on `gateway`), VAT and invoice included. A website that already holds a live window, a
    website that is not live or not on our servers, an account not in good standing (§2.46), a bad
    start, a full server or a declined charge is `422` with a `refusal.eventMode.*` key and the slot is
    released; a missing payment method is `422 PAYMENT_METHOD_REQUIRED` with the payment step, and the
    slot is kept for that payment. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteEventModeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteEventMode]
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
    body: BookSiteEventModeBody,
) -> Error | SiteEventMode | None:
    """Book an event mode window now or for a scheduled start.

     Books the window `code` starting at `starts_at` (omitted or past = now; at most 365 days ahead). The
    slot is held first, so a server with no room for the window at that time is refused before anything
    is charged; then the window is bought as the extra of the same code (wallet credit first, then the
    saved method on `gateway`), VAT and invoice included. A website that already holds a live window, a
    website that is not live or not on our servers, an account not in good standing (§2.46), a bad
    start, a full server or a declined charge is `422` with a `refusal.eventMode.*` key and the slot is
    released; a missing payment method is `422 PAYMENT_METHOD_REQUIRED` with the payment step, and the
    slot is kept for that payment. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BookSiteEventModeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteEventMode
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
