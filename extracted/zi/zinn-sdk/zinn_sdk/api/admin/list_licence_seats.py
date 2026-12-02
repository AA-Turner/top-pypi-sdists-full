from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.licence_seat_pool_list import LicenceSeatPoolList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/licence-seats",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LicenceSeatPoolList | None:
    if response.status_code == 200:
        response_200 = LicenceSeatPoolList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LicenceSeatPoolList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LicenceSeatPoolList]:
    """Fleet licence seats — owned, used and free, per product (staff).

     Every licence-bearing fleet product (CloudLinux · LiteSpeed · KernelCare · Imunify) with **both**
    axes on one row: the worst `licence_state` observed across the fleet (the expiry question) and the
    seat counts (the capacity question). `seats_used` is derived from enrolled worker hosts on every
    read and is never a stored number, so it cannot drift from the fleet; `seats_owned` is operator-
    recorded for the three account-level CloudLinux Network products and derived from the registered
    serials for LiteSpeed, whose licences are individually numbered and IP-bound.

    `position` is the flag to act on: `ok`, `warn` (down to the last free seat — buy now), `exhausted`
    (provisioning is already refused) or `unrecorded` (no seat pool row, so the engine cannot say and
    refuses to build a box on an unknown). ⛔ An unrecorded pool is deliberately **not** `ok` and reports
    zero owned — read `position`, not the counts.

    Unpaginated: the collection is the four products of
    `engine.platform.fleet.LICENCE_BEARING_COMPONENTS` and cannot grow without a code change. ⛔ No
    serial, key or activation token is ever returned — `vault_ref` is a Vault path. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeatPoolList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LicenceSeatPoolList | None:
    """Fleet licence seats — owned, used and free, per product (staff).

     Every licence-bearing fleet product (CloudLinux · LiteSpeed · KernelCare · Imunify) with **both**
    axes on one row: the worst `licence_state` observed across the fleet (the expiry question) and the
    seat counts (the capacity question). `seats_used` is derived from enrolled worker hosts on every
    read and is never a stored number, so it cannot drift from the fleet; `seats_owned` is operator-
    recorded for the three account-level CloudLinux Network products and derived from the registered
    serials for LiteSpeed, whose licences are individually numbered and IP-bound.

    `position` is the flag to act on: `ok`, `warn` (down to the last free seat — buy now), `exhausted`
    (provisioning is already refused) or `unrecorded` (no seat pool row, so the engine cannot say and
    refuses to build a box on an unknown). ⛔ An unrecorded pool is deliberately **not** `ok` and reports
    zero owned — read `position`, not the counts.

    Unpaginated: the collection is the four products of
    `engine.platform.fleet.LICENCE_BEARING_COMPONENTS` and cannot grow without a code change. ⛔ No
    serial, key or activation token is ever returned — `vault_ref` is a Vault path. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeatPoolList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | LicenceSeatPoolList]:
    """Fleet licence seats — owned, used and free, per product (staff).

     Every licence-bearing fleet product (CloudLinux · LiteSpeed · KernelCare · Imunify) with **both**
    axes on one row: the worst `licence_state` observed across the fleet (the expiry question) and the
    seat counts (the capacity question). `seats_used` is derived from enrolled worker hosts on every
    read and is never a stored number, so it cannot drift from the fleet; `seats_owned` is operator-
    recorded for the three account-level CloudLinux Network products and derived from the registered
    serials for LiteSpeed, whose licences are individually numbered and IP-bound.

    `position` is the flag to act on: `ok`, `warn` (down to the last free seat — buy now), `exhausted`
    (provisioning is already refused) or `unrecorded` (no seat pool row, so the engine cannot say and
    refuses to build a box on an unknown). ⛔ An unrecorded pool is deliberately **not** `ok` and reports
    zero owned — read `position`, not the counts.

    Unpaginated: the collection is the four products of
    `engine.platform.fleet.LICENCE_BEARING_COMPONENTS` and cannot grow without a code change. ⛔ No
    serial, key or activation token is ever returned — `vault_ref` is a Vault path. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeatPoolList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | LicenceSeatPoolList | None:
    """Fleet licence seats — owned, used and free, per product (staff).

     Every licence-bearing fleet product (CloudLinux · LiteSpeed · KernelCare · Imunify) with **both**
    axes on one row: the worst `licence_state` observed across the fleet (the expiry question) and the
    seat counts (the capacity question). `seats_used` is derived from enrolled worker hosts on every
    read and is never a stored number, so it cannot drift from the fleet; `seats_owned` is operator-
    recorded for the three account-level CloudLinux Network products and derived from the registered
    serials for LiteSpeed, whose licences are individually numbered and IP-bound.

    `position` is the flag to act on: `ok`, `warn` (down to the last free seat — buy now), `exhausted`
    (provisioning is already refused) or `unrecorded` (no seat pool row, so the engine cannot say and
    refuses to build a box on an unknown). ⛔ An unrecorded pool is deliberately **not** `ok` and reports
    zero owned — read `position`, not the counts.

    Unpaginated: the collection is the four products of
    `engine.platform.fleet.LICENCE_BEARING_COMPONENTS` and cannot grow without a code change. ⛔ No
    serial, key or activation token is ever returned — `vault_ref` is a Vault path. Requires staff +
    `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeatPoolList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
