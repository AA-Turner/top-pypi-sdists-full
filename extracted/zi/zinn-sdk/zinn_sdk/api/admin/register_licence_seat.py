from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.licence_seat import LicenceSeat
from ...models.licence_seat_create import LicenceSeatCreate
from ...models.register_licence_seat_product import RegisterLicenceSeatProduct
from ...types import Response


def _get_kwargs(
    product: RegisterLicenceSeatProduct,
    *,
    body: LicenceSeatCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/licence-seats/{product}/serials".format(
            product=quote(str(product), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LicenceSeat | None:
    if response.status_code == 201:
        response_201 = LicenceSeat.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | LicenceSeat]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    product: RegisterLicenceSeatProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatCreate,
) -> Response[Error | LicenceSeat]:
    """Register an individually-numbered licence we have bought (staff, audit-logged).

     For a pool-managed product only — LiteSpeed today. A LiteSpeed licence is a serial bound to one
    server's IP on activation, so unlike the account-level CloudLinux Network keys it cannot be copied
    onto a second box, and the pool is bought ahead and claimed one per host (docs/47 §2). Registering a
    serial is what raises the product's `seats_owned`.

    ⛔ **There is no `serial` field and there must never be one.** The value lives in Vault at
    `vault_ref`; accepting it here would put a credential in a request body, an audit row and a
    browser's memory in one go. A duplicate `label` is a `409`, because seats are counted from these
    rows and a second row would claim a licence we have not bought. Requires staff + `fleet.manage`.

    Args:
        product (RegisterLicenceSeatProduct):
        body (LicenceSeatCreate): ⛔ **No `serial` field, deliberately.** The value belongs in
            Vault at `vault_ref`; accepting it here would put a credential in a request body, an audit
            row and a browser's memory at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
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
    product: RegisterLicenceSeatProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatCreate,
) -> Error | LicenceSeat | None:
    """Register an individually-numbered licence we have bought (staff, audit-logged).

     For a pool-managed product only — LiteSpeed today. A LiteSpeed licence is a serial bound to one
    server's IP on activation, so unlike the account-level CloudLinux Network keys it cannot be copied
    onto a second box, and the pool is bought ahead and claimed one per host (docs/47 §2). Registering a
    serial is what raises the product's `seats_owned`.

    ⛔ **There is no `serial` field and there must never be one.** The value lives in Vault at
    `vault_ref`; accepting it here would put a credential in a request body, an audit row and a
    browser's memory in one go. A duplicate `label` is a `409`, because seats are counted from these
    rows and a second row would claim a licence we have not bought. Requires staff + `fleet.manage`.

    Args:
        product (RegisterLicenceSeatProduct):
        body (LicenceSeatCreate): ⛔ **No `serial` field, deliberately.** The value belongs in
            Vault at `vault_ref`; accepting it here would put a credential in a request body, an audit
            row and a browser's memory at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeat
    """

    return sync_detailed(
        product=product,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    product: RegisterLicenceSeatProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatCreate,
) -> Response[Error | LicenceSeat]:
    """Register an individually-numbered licence we have bought (staff, audit-logged).

     For a pool-managed product only — LiteSpeed today. A LiteSpeed licence is a serial bound to one
    server's IP on activation, so unlike the account-level CloudLinux Network keys it cannot be copied
    onto a second box, and the pool is bought ahead and claimed one per host (docs/47 §2). Registering a
    serial is what raises the product's `seats_owned`.

    ⛔ **There is no `serial` field and there must never be one.** The value lives in Vault at
    `vault_ref`; accepting it here would put a credential in a request body, an audit row and a
    browser's memory in one go. A duplicate `label` is a `409`, because seats are counted from these
    rows and a second row would claim a licence we have not bought. Requires staff + `fleet.manage`.

    Args:
        product (RegisterLicenceSeatProduct):
        body (LicenceSeatCreate): ⛔ **No `serial` field, deliberately.** The value belongs in
            Vault at `vault_ref`; accepting it here would put a credential in a request body, an audit
            row and a browser's memory at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LicenceSeat]
    """

    kwargs = _get_kwargs(
        product=product,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    product: RegisterLicenceSeatProduct,
    *,
    client: AuthenticatedClient | Client,
    body: LicenceSeatCreate,
) -> Error | LicenceSeat | None:
    """Register an individually-numbered licence we have bought (staff, audit-logged).

     For a pool-managed product only — LiteSpeed today. A LiteSpeed licence is a serial bound to one
    server's IP on activation, so unlike the account-level CloudLinux Network keys it cannot be copied
    onto a second box, and the pool is bought ahead and claimed one per host (docs/47 §2). Registering a
    serial is what raises the product's `seats_owned`.

    ⛔ **There is no `serial` field and there must never be one.** The value lives in Vault at
    `vault_ref`; accepting it here would put a credential in a request body, an audit row and a
    browser's memory in one go. A duplicate `label` is a `409`, because seats are counted from these
    rows and a second row would claim a licence we have not bought. Requires staff + `fleet.manage`.

    Args:
        product (RegisterLicenceSeatProduct):
        body (LicenceSeatCreate): ⛔ **No `serial` field, deliberately.** The value belongs in
            Vault at `vault_ref`; accepting it here would put a credential in a request body, an audit
            row and a browser's memory at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LicenceSeat
    """

    return (
        await asyncio_detailed(
            product=product,
            client=client,
            body=body,
        )
    ).parsed
