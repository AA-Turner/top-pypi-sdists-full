from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_batch_request import MigrationBatchRequest
from ...models.migration_dry_run import MigrationDryRun
from ...types import Response


def _get_kwargs(
    *,
    body: MigrationBatchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/migrations/plan",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationDryRun | None:
    if response.status_code == 200:
        response_200 = MigrationDryRun.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | MigrationDryRun]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Response[Error | MigrationDryRun]:
    """Dry-run a fleet migration — what it WOULD do (staff).

     Plans every site in the proposed batch against a **shared, decrementing** capacity model and writes
    nothing at all. This is the endpoint that stops an operator discovering a pool has no room 380 sites
    into a 400-site batch: a naive check asks "is there space for this site?" once per site against an
    unchanging fleet and answers yes 400 times from the same 40 free slots (docs/88 §7). Every site is
    reported, **including the ones that cannot be placed** — a count and an early exit would leave the
    stranded sites to be discovered later — and each blocked move carries a sentence naming the
    constraint that bit, so the operator knows whether to add a box or fix a pool label. Destinations
    are resolved through the same pool predicate as an initial placement, so a Footprint-Free site can
    never be planned onto a mainstream box (docs/88 §2). Requires staff + `fleet.view` — looking at what
    a move would do is a read.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDryRun]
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
    body: MigrationBatchRequest,
) -> Error | MigrationDryRun | None:
    """Dry-run a fleet migration — what it WOULD do (staff).

     Plans every site in the proposed batch against a **shared, decrementing** capacity model and writes
    nothing at all. This is the endpoint that stops an operator discovering a pool has no room 380 sites
    into a 400-site batch: a naive check asks "is there space for this site?" once per site against an
    unchanging fleet and answers yes 400 times from the same 40 free slots (docs/88 §7). Every site is
    reported, **including the ones that cannot be placed** — a count and an early exit would leave the
    stranded sites to be discovered later — and each blocked move carries a sentence naming the
    constraint that bit, so the operator knows whether to add a box or fix a pool label. Destinations
    are resolved through the same pool predicate as an initial placement, so a Footprint-Free site can
    never be planned onto a mainstream box (docs/88 §2). Requires staff + `fleet.view` — looking at what
    a move would do is a read.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDryRun
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Response[Error | MigrationDryRun]:
    """Dry-run a fleet migration — what it WOULD do (staff).

     Plans every site in the proposed batch against a **shared, decrementing** capacity model and writes
    nothing at all. This is the endpoint that stops an operator discovering a pool has no room 380 sites
    into a 400-site batch: a naive check asks "is there space for this site?" once per site against an
    unchanging fleet and answers yes 400 times from the same 40 free slots (docs/88 §7). Every site is
    reported, **including the ones that cannot be placed** — a count and an early exit would leave the
    stranded sites to be discovered later — and each blocked move carries a sentence naming the
    constraint that bit, so the operator knows whether to add a box or fix a pool label. Destinations
    are resolved through the same pool predicate as an initial placement, so a Footprint-Free site can
    never be planned onto a mainstream box (docs/88 §2). Requires staff + `fleet.view` — looking at what
    a move would do is a read.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDryRun]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Error | MigrationDryRun | None:
    """Dry-run a fleet migration — what it WOULD do (staff).

     Plans every site in the proposed batch against a **shared, decrementing** capacity model and writes
    nothing at all. This is the endpoint that stops an operator discovering a pool has no room 380 sites
    into a 400-site batch: a naive check asks "is there space for this site?" once per site against an
    unchanging fleet and answers yes 400 times from the same 40 free slots (docs/88 §7). Every site is
    reported, **including the ones that cannot be placed** — a count and an early exit would leave the
    stranded sites to be discovered later — and each blocked move carries a sentence naming the
    constraint that bit, so the operator knows whether to add a box or fix a pool label. Destinations
    are resolved through the same pool predicate as an initial placement, so a Footprint-Free site can
    never be planned onto a mainstream box (docs/88 §2). Requires staff + `fleet.view` — looking at what
    a move would do is a read.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDryRun
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
