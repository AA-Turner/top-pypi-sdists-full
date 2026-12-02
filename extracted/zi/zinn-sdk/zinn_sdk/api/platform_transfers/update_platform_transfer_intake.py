from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_transfer import PlatformTransfer
from ...models.platform_transfer_intake import PlatformTransferIntake
from ...types import Response


def _get_kwargs(
    transfer_id: UUID,
    *,
    body: PlatformTransferIntake,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/platform-transfers/{transfer_id}/intake".format(
            transfer_id=quote(str(transfer_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformTransfer | None:
    if response.status_code == 200:
        response_200 = PlatformTransfer.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PlatformTransfer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferIntake,
) -> Response[Error | PlatformTransfer]:
    """Give or change the store details a transfer needs.

     The guided details step: store addresses, how we access each store, logins, the contact and the
    preferred window. Every field is optional; only those present are applied. **Logins are written to
    the secrets vault only** — the response carries a masked hint and `has_*_credentials`, never the
    secret — and are deleted when the job ends. Each address is checked for reachability
    (`intake_checks`). A paid transfer in `awaiting_customer` moves to `queued` once nothing is missing.
    Refused with `422` while the migration is running or after it has finished. Requires `billing.view`.

    Args:
        transfer_id (UUID):
        body (PlatformTransferIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferIntake,
) -> Error | PlatformTransfer | None:
    """Give or change the store details a transfer needs.

     The guided details step: store addresses, how we access each store, logins, the contact and the
    preferred window. Every field is optional; only those present are applied. **Logins are written to
    the secrets vault only** — the response carries a masked hint and `has_*_credentials`, never the
    secret — and are deleted when the job ends. Each address is checked for reachability
    (`intake_checks`). A paid transfer in `awaiting_customer` moves to `queued` once nothing is missing.
    Refused with `422` while the migration is running or after it has finished. Requires `billing.view`.

    Args:
        transfer_id (UUID):
        body (PlatformTransferIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return sync_detailed(
        transfer_id=transfer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferIntake,
) -> Response[Error | PlatformTransfer]:
    """Give or change the store details a transfer needs.

     The guided details step: store addresses, how we access each store, logins, the contact and the
    preferred window. Every field is optional; only those present are applied. **Logins are written to
    the secrets vault only** — the response carries a masked hint and `has_*_credentials`, never the
    secret — and are deleted when the job ends. Each address is checked for reachability
    (`intake_checks`). A paid transfer in `awaiting_customer` moves to `queued` once nothing is missing.
    Refused with `422` while the migration is running or after it has finished. Requires `billing.view`.

    Args:
        transfer_id (UUID):
        body (PlatformTransferIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferIntake,
) -> Error | PlatformTransfer | None:
    """Give or change the store details a transfer needs.

     The guided details step: store addresses, how we access each store, logins, the contact and the
    preferred window. Every field is optional; only those present are applied. **Logins are written to
    the secrets vault only** — the response carries a masked hint and `has_*_credentials`, never the
    secret — and are deleted when the job ends. Each address is checked for reachability
    (`intake_checks`). A paid transfer in `awaiting_customer` moves to `queued` once nothing is missing.
    Refused with `422` while the migration is running or after it has finished. Requires `billing.view`.

    Args:
        transfer_id (UUID):
        body (PlatformTransferIntake):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            client=client,
            body=body,
        )
    ).parsed
