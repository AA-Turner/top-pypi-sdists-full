from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_allowances import SiteAllowances
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/allowances".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteAllowances | None:
    if response.status_code == 200:
        response_200 = SiteAllowances.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteAllowances]:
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
) -> Response[Error | SiteAllowances]:
    """What one site is allowed, and where each figure comes from (staff).

     Three figures per allowance, deliberately: what the **plan** grants, what an **override** states,
    and what is **effective**. One number would make the console's "revert" a guess — a staff member has
    to be able to see what removing the override would return the site to.

    ⛔ `overridable` is the list of keys this site's platform can actually enforce, and it is **empty on
    every managed hosting line**: there a disk ceiling belongs to the package *type* (moving it is a
    chargeable plan change, not a per-site edit) and an inode limit does not exist at any level. A
    console must read it **before** offering the control, so the screen says "not available on this
    platform" rather than presenting an input whose value would be stored, displayed, audited and
    enforced by nothing.

    `unsupported_reason` is a **stable code**, never prose — the console localises it (§2.7). Requires
    staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAllowances]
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
) -> Error | SiteAllowances | None:
    """What one site is allowed, and where each figure comes from (staff).

     Three figures per allowance, deliberately: what the **plan** grants, what an **override** states,
    and what is **effective**. One number would make the console's "revert" a guess — a staff member has
    to be able to see what removing the override would return the site to.

    ⛔ `overridable` is the list of keys this site's platform can actually enforce, and it is **empty on
    every managed hosting line**: there a disk ceiling belongs to the package *type* (moving it is a
    chargeable plan change, not a per-site edit) and an inode limit does not exist at any level. A
    console must read it **before** offering the control, so the screen says "not available on this
    platform" rather than presenting an input whose value would be stored, displayed, audited and
    enforced by nothing.

    `unsupported_reason` is a **stable code**, never prose — the console localises it (§2.7). Requires
    staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAllowances
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteAllowances]:
    """What one site is allowed, and where each figure comes from (staff).

     Three figures per allowance, deliberately: what the **plan** grants, what an **override** states,
    and what is **effective**. One number would make the console's "revert" a guess — a staff member has
    to be able to see what removing the override would return the site to.

    ⛔ `overridable` is the list of keys this site's platform can actually enforce, and it is **empty on
    every managed hosting line**: there a disk ceiling belongs to the package *type* (moving it is a
    chargeable plan change, not a per-site edit) and an inode limit does not exist at any level. A
    console must read it **before** offering the control, so the screen says "not available on this
    platform" rather than presenting an input whose value would be stored, displayed, audited and
    enforced by nothing.

    `unsupported_reason` is a **stable code**, never prose — the console localises it (§2.7). Requires
    staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAllowances]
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
) -> Error | SiteAllowances | None:
    """What one site is allowed, and where each figure comes from (staff).

     Three figures per allowance, deliberately: what the **plan** grants, what an **override** states,
    and what is **effective**. One number would make the console's "revert" a guess — a staff member has
    to be able to see what removing the override would return the site to.

    ⛔ `overridable` is the list of keys this site's platform can actually enforce, and it is **empty on
    every managed hosting line**: there a disk ceiling belongs to the package *type* (moving it is a
    chargeable plan change, not a per-site edit) and an inode limit does not exist at any level. A
    console must read it **before** offering the control, so the screen says "not available on this
    platform" rather than presenting an input whose value would be stored, displayed, audited and
    enforced by nothing.

    `unsupported_reason` is a **stable code**, never prose — the console localises it (§2.7). Requires
    staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAllowances
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
