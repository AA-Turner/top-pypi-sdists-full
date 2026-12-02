from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/sites/{site_id}/allowances".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Remove the override — the way back to the plan's own allowances (staff).

     ⛔ `204` whether or not an override existed. Deleting an absent one is the state the caller asked
    for, and a `404` there would make a console's revert button fail on a second click for a reason the
    staff member cannot act on. Audit-logged with the value that was removed, and the plan's own ceiling
    is pushed back to the box.

    ⛔⛔ **`422` when the plan states no allowance for a key the override caps**, because removing it
    could not then take the ceiling back: applying a quota cannot express *"remove the cap"* (a literal
    `0` means "no quota" on some filesystems and "no space at all" on others), so the box would keep the
    override's ceiling while every surface reported none. Every Footprint-Free plan states no disk
    allowance, so this is an ordinary case rather than a corner. The refusal names the way that does
    work: give the plan the allowance (`revisePlan`), or leave the override in place.

    Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove the override — the way back to the plan's own allowances (staff).

     ⛔ `204` whether or not an override existed. Deleting an absent one is the state the caller asked
    for, and a `404` there would make a console's revert button fail on a second click for a reason the
    staff member cannot act on. Audit-logged with the value that was removed, and the plan's own ceiling
    is pushed back to the box.

    ⛔⛔ **`422` when the plan states no allowance for a key the override caps**, because removing it
    could not then take the ceiling back: applying a quota cannot express *"remove the cap"* (a literal
    `0` means "no quota" on some filesystems and "no space at all" on others), so the box would keep the
    override's ceiling while every surface reported none. Every Footprint-Free plan states no disk
    allowance, so this is an ordinary case rather than a corner. The refusal names the way that does
    work: give the plan the allowance (`revisePlan`), or leave the override in place.

    Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove the override — the way back to the plan's own allowances (staff).

     ⛔ `204` whether or not an override existed. Deleting an absent one is the state the caller asked
    for, and a `404` there would make a console's revert button fail on a second click for a reason the
    staff member cannot act on. Audit-logged with the value that was removed, and the plan's own ceiling
    is pushed back to the box.

    ⛔⛔ **`422` when the plan states no allowance for a key the override caps**, because removing it
    could not then take the ceiling back: applying a quota cannot express *"remove the cap"* (a literal
    `0` means "no quota" on some filesystems and "no space at all" on others), so the box would keep the
    override's ceiling while every surface reported none. Every Footprint-Free plan states no disk
    allowance, so this is an ordinary case rather than a corner. The refusal names the way that does
    work: give the plan the allowance (`revisePlan`), or leave the override in place.

    Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove the override — the way back to the plan's own allowances (staff).

     ⛔ `204` whether or not an override existed. Deleting an absent one is the state the caller asked
    for, and a `404` there would make a console's revert button fail on a second click for a reason the
    staff member cannot act on. Audit-logged with the value that was removed, and the plan's own ceiling
    is pushed back to the box.

    ⛔⛔ **`422` when the plan states no allowance for a key the override caps**, because removing it
    could not then take the ceiling back: applying a quota cannot express *"remove the cap"* (a literal
    `0` means "no quota" on some filesystems and "no space at all" on others), so the box would keep the
    override's ceiling while every surface reported none. Every Footprint-Free plan states no disk
    allowance, so this is an ordinary case rather than a corner. The refusal names the way that does
    work: give the plan the allowance (`revisePlan`), or leave the override in place.

    Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
