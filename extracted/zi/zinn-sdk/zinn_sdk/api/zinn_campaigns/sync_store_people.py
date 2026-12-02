from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_people_batch import StorePeopleBatch
from ...models.store_people_synced import StorePeopleSynced
from ...types import Response


def _get_kwargs(
    *,
    body: StorePeopleBatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/people",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StorePeopleSynced | None:
    if response.status_code == 200:
        response_200 = StorePeopleSynced.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | StorePeopleSynced]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StorePeopleBatch,
) -> Response[Error | StorePeopleSynced]:
    """The store plugin syncs its WordPress users and store customers into Zinn® Campaigns contacts.

     Store token only (docs/1297 §9.5, docs/1052 F30). A batch of 1-100 people from the plugin's
    resumable backfill, its live hooks or its daily reconcile, applied as one batched upsert keyed by
    organisation + e-mail hash. `op: upsert` creates or fills in the contact and records this store's
    source (`attributes.sources[]`); it never sets a contact's status, so an unsubscribed, bounced or
    complained person stays suppressed, and a new person whose address is on the organisation's
    suppression list arrives suppressed. A synced person gets NO consent and joins NO list, so no
    campaign can select them; the one exception is the e-mail soft opt-in, written only when
    `soft_opt_in` states the opt-out the store gave and only for a store customer with at least one paid
    order (never SMS or WhatsApp). `op: delete` removes this store's source and the contact with its
    last source unless it holds a consent of its own; `op: erase` (the WordPress privacy eraser) deletes
    the contact on its last source whatever it holds and keeps only the suppression hash and the
    number's opt-out. A person the engine cannot take is listed in `rejected` by index (an invalid or
    role address, or `contactLimit` when the plan's contact allowance is full, with `limit_reached:
    true`); the rest of the batch still applies.

    Args:
        body (StorePeopleBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorePeopleSynced]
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
    body: StorePeopleBatch,
) -> Error | StorePeopleSynced | None:
    """The store plugin syncs its WordPress users and store customers into Zinn® Campaigns contacts.

     Store token only (docs/1297 §9.5, docs/1052 F30). A batch of 1-100 people from the plugin's
    resumable backfill, its live hooks or its daily reconcile, applied as one batched upsert keyed by
    organisation + e-mail hash. `op: upsert` creates or fills in the contact and records this store's
    source (`attributes.sources[]`); it never sets a contact's status, so an unsubscribed, bounced or
    complained person stays suppressed, and a new person whose address is on the organisation's
    suppression list arrives suppressed. A synced person gets NO consent and joins NO list, so no
    campaign can select them; the one exception is the e-mail soft opt-in, written only when
    `soft_opt_in` states the opt-out the store gave and only for a store customer with at least one paid
    order (never SMS or WhatsApp). `op: delete` removes this store's source and the contact with its
    last source unless it holds a consent of its own; `op: erase` (the WordPress privacy eraser) deletes
    the contact on its last source whatever it holds and keeps only the suppression hash and the
    number's opt-out. A person the engine cannot take is listed in `rejected` by index (an invalid or
    role address, or `contactLimit` when the plan's contact allowance is full, with `limit_reached:
    true`); the rest of the batch still applies.

    Args:
        body (StorePeopleBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorePeopleSynced
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StorePeopleBatch,
) -> Response[Error | StorePeopleSynced]:
    """The store plugin syncs its WordPress users and store customers into Zinn® Campaigns contacts.

     Store token only (docs/1297 §9.5, docs/1052 F30). A batch of 1-100 people from the plugin's
    resumable backfill, its live hooks or its daily reconcile, applied as one batched upsert keyed by
    organisation + e-mail hash. `op: upsert` creates or fills in the contact and records this store's
    source (`attributes.sources[]`); it never sets a contact's status, so an unsubscribed, bounced or
    complained person stays suppressed, and a new person whose address is on the organisation's
    suppression list arrives suppressed. A synced person gets NO consent and joins NO list, so no
    campaign can select them; the one exception is the e-mail soft opt-in, written only when
    `soft_opt_in` states the opt-out the store gave and only for a store customer with at least one paid
    order (never SMS or WhatsApp). `op: delete` removes this store's source and the contact with its
    last source unless it holds a consent of its own; `op: erase` (the WordPress privacy eraser) deletes
    the contact on its last source whatever it holds and keeps only the suppression hash and the
    number's opt-out. A person the engine cannot take is listed in `rejected` by index (an invalid or
    role address, or `contactLimit` when the plan's contact allowance is full, with `limit_reached:
    true`); the rest of the batch still applies.

    Args:
        body (StorePeopleBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StorePeopleSynced]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StorePeopleBatch,
) -> Error | StorePeopleSynced | None:
    """The store plugin syncs its WordPress users and store customers into Zinn® Campaigns contacts.

     Store token only (docs/1297 §9.5, docs/1052 F30). A batch of 1-100 people from the plugin's
    resumable backfill, its live hooks or its daily reconcile, applied as one batched upsert keyed by
    organisation + e-mail hash. `op: upsert` creates or fills in the contact and records this store's
    source (`attributes.sources[]`); it never sets a contact's status, so an unsubscribed, bounced or
    complained person stays suppressed, and a new person whose address is on the organisation's
    suppression list arrives suppressed. A synced person gets NO consent and joins NO list, so no
    campaign can select them; the one exception is the e-mail soft opt-in, written only when
    `soft_opt_in` states the opt-out the store gave and only for a store customer with at least one paid
    order (never SMS or WhatsApp). `op: delete` removes this store's source and the contact with its
    last source unless it holds a consent of its own; `op: erase` (the WordPress privacy eraser) deletes
    the contact on its last source whatever it holds and keeps only the suppression hash and the
    number's opt-out. A person the engine cannot take is listed in `rejected` by index (an invalid or
    role address, or `contactLimit` when the plan's contact allowance is full, with `limit_reached:
    true`); the rest of the batch still applies.

    Args:
        body (StorePeopleBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StorePeopleSynced
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
