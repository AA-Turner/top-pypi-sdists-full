from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.licence_seat_pool import LicenceSeatPool
from ...models.licence_seat_pool_update import LicenceSeatPoolUpdate
from ...models.set_licence_seat_pool_product import SetLicenceSeatPoolProduct
from ...types import Response


def _get_kwargs(
    product: SetLicenceSeatPoolProduct,
    *,
    body: LicenceSeatPoolUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/licence-seats/{product}".format(
            product=quote(str(product), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LicenceSeatPool | None:
    if response.status_code == 200:
        response_200 = LicenceSeatPool.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | LicenceSeatPool]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: SetLicenceSeatPoolProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatPoolUpdate,
) -> Response[Error | LicenceSeatPool]:
    """Record how many seats of a product we own (staff, audit-logged).

     The operator-owned half, and the reason seat monitoring works today rather than after a vendor API
    is solved: CloudLinux Network reports these numbers, but its v2 API surface is unknown and
    `/api/v2/*` rejects identically with and without credentials (docs/70 §4b). So the count is a row an
    operator can set, and a future sync is an upgrade to `source`, not a dependency.

    ⛔ `seats_owned` is a **409** for a pool-managed product (LiteSpeed): its seat count is the number of
    registered serials, and accepting a typed figure that the engine then ignores would tell the
    operator their change had landed when it had not. Register a serial instead. Requires staff +
    `fleet.manage`.

    Args:
        product (SetLicenceSeatPoolProduct):
        body (LicenceSeatPoolUpdate): Every field optional so a note can be corrected without
            restating the count; at least one is required. ⛔ `seats_owned` on a pool-managed product
            is a `409`, not a silent no-op — see the endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeatPool]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    product: SetLicenceSeatPoolProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatPoolUpdate,
) -> Error | LicenceSeatPool | None:
    """Record how many seats of a product we own (staff, audit-logged).

     The operator-owned half, and the reason seat monitoring works today rather than after a vendor API
    is solved: CloudLinux Network reports these numbers, but its v2 API surface is unknown and
    `/api/v2/*` rejects identically with and without credentials (docs/70 §4b). So the count is a row an
    operator can set, and a future sync is an upgrade to `source`, not a dependency.

    ⛔ `seats_owned` is a **409** for a pool-managed product (LiteSpeed): its seat count is the number of
    registered serials, and accepting a typed figure that the engine then ignores would tell the
    operator their change had landed when it had not. Register a serial instead. Requires staff +
    `fleet.manage`.

    Args:
        product (SetLicenceSeatPoolProduct):
        body (LicenceSeatPoolUpdate): Every field optional so a note can be corrected without
            restating the count; at least one is required. ⛔ `seats_owned` on a pool-managed product
            is a `409`, not a silent no-op — see the endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeatPool
    """

    return sync_detailed(
        product=product,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    product: SetLicenceSeatPoolProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatPoolUpdate,
) -> Response[Error | LicenceSeatPool]:
    """Record how many seats of a product we own (staff, audit-logged).

     The operator-owned half, and the reason seat monitoring works today rather than after a vendor API
    is solved: CloudLinux Network reports these numbers, but its v2 API surface is unknown and
    `/api/v2/*` rejects identically with and without credentials (docs/70 §4b). So the count is a row an
    operator can set, and a future sync is an upgrade to `source`, not a dependency.

    ⛔ `seats_owned` is a **409** for a pool-managed product (LiteSpeed): its seat count is the number of
    registered serials, and accepting a typed figure that the engine then ignores would tell the
    operator their change had landed when it had not. Register a serial instead. Requires staff +
    `fleet.manage`.

    Args:
        product (SetLicenceSeatPoolProduct):
        body (LicenceSeatPoolUpdate): Every field optional so a note can be corrected without
            restating the count; at least one is required. ⛔ `seats_owned` on a pool-managed product
            is a `409`, not a silent no-op — see the endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeatPool]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: SetLicenceSeatPoolProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatPoolUpdate,
) -> Error | LicenceSeatPool | None:
    """Record how many seats of a product we own (staff, audit-logged).

     The operator-owned half, and the reason seat monitoring works today rather than after a vendor API
    is solved: CloudLinux Network reports these numbers, but its v2 API surface is unknown and
    `/api/v2/*` rejects identically with and without credentials (docs/70 §4b). So the count is a row an
    operator can set, and a future sync is an upgrade to `source`, not a dependency.

    ⛔ `seats_owned` is a **409** for a pool-managed product (LiteSpeed): its seat count is the number of
    registered serials, and accepting a typed figure that the engine then ignores would tell the
    operator their change had landed when it had not. Register a serial instead. Requires staff +
    `fleet.manage`.

    Args:
        product (SetLicenceSeatPoolProduct):
        body (LicenceSeatPoolUpdate): Every field optional so a note can be corrected without
            restating the count; at least one is required. ⛔ `seats_owned` on a pool-managed product
            is a `409`, not a silent no-op — see the endpoint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeatPool
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
            body=body,
        )
    ).parsed
