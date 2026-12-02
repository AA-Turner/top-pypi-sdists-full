from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crypto_auto_renew_admin_row import CryptoAutoRenewAdminRow
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    auto_renew_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/crypto-auto-renew/{auto_renew_id}/cancel".format(
            auto_renew_id=quote(str(auto_renew_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CryptoAutoRenewAdminRow | Error | None:
    if response.status_code == 200:
        response_200 = CryptoAutoRenewAdminRow.from_dict(response.json())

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
) -> Response[CryptoAutoRenewAdminRow | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CryptoAutoRenewAdminRow | Error]:
    """Stop one customer's crypto auto-renew (staff).

     Tells NOWPayments to stop the links first, then records the choice as cancelled; the next renewal is
    invoiced as usual. Audited. Requires staff + `billing.payment.manage`.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewAdminRow | Error]
    """

    kwargs = _get_kwargs(
        auto_renew_id=auto_renew_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CryptoAutoRenewAdminRow | Error | None:
    """Stop one customer's crypto auto-renew (staff).

     Tells NOWPayments to stop the links first, then records the choice as cancelled; the next renewal is
    invoiced as usual. Audited. Requires staff + `billing.payment.manage`.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewAdminRow | Error
    """

    return sync_detailed(
        auto_renew_id=auto_renew_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CryptoAutoRenewAdminRow | Error]:
    """Stop one customer's crypto auto-renew (staff).

     Tells NOWPayments to stop the links first, then records the choice as cancelled; the next renewal is
    invoiced as usual. Audited. Requires staff + `billing.payment.manage`.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewAdminRow | Error]
    """

    kwargs = _get_kwargs(
        auto_renew_id=auto_renew_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CryptoAutoRenewAdminRow | Error | None:
    """Stop one customer's crypto auto-renew (staff).

     Tells NOWPayments to stop the links first, then records the choice as cancelled; the next renewal is
    invoiced as usual. Audited. Requires staff + `billing.payment.manage`.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewAdminRow | Error
    """

    return (
        await asyncio_detailed(
            auto_renew_id=auto_renew_id,
            client=client,
        )
    ).parsed
