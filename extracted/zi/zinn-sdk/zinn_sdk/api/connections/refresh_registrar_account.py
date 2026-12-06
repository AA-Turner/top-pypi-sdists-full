from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registrar_account_refresh import RegistrarAccountRefresh
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/registrar-accounts/{connection_id}/refresh".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrarAccountRefresh | None:
    if response.status_code == 200:
        response_200 = RegistrarAccountRefresh.from_dict(response.json())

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
) -> Response[Error | RegistrarAccountRefresh]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistrarAccountRefresh]:
    """Re-read one linked registrar account now.

     Asks the registrar for the account's current domain list and reconciles it: new domains appear,
    changed ones are updated, and domains the account **no longer lists** are retired.

    Then **re-reads every listed domain on its own** (expiry, lock, auto-renew, delegation) as a durable
    job, bounded per key: the account reads `importing` until it is done (`checking: true`). A flag the
    per-domain read states is never overwritten by the account listing afterwards.

    ⛔ `retired` is reported rather than swallowed. A refresh that retires forty domains is either a
    transfer the customer made or a key that has lost access, and both need saying out loud.

    ⛔ A registrar that refuses answers **200 with `refused` set**, not a 5xx. The customer's own key or
    their registrar declined — that is an answer they can act on, and an error status makes the client
    render an anonymous failure where a specific, fixable sentence belongs. When `refused` is set every
    count is `0` and **nothing was retired**: a vendor outage is not a portfolio change.

    Spends the customer's own vendor quota, so it requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarAccountRefresh]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistrarAccountRefresh | None:
    """Re-read one linked registrar account now.

     Asks the registrar for the account's current domain list and reconciles it: new domains appear,
    changed ones are updated, and domains the account **no longer lists** are retired.

    Then **re-reads every listed domain on its own** (expiry, lock, auto-renew, delegation) as a durable
    job, bounded per key: the account reads `importing` until it is done (`checking: true`). A flag the
    per-domain read states is never overwritten by the account listing afterwards.

    ⛔ `retired` is reported rather than swallowed. A refresh that retires forty domains is either a
    transfer the customer made or a key that has lost access, and both need saying out loud.

    ⛔ A registrar that refuses answers **200 with `refused` set**, not a 5xx. The customer's own key or
    their registrar declined — that is an answer they can act on, and an error status makes the client
    render an anonymous failure where a specific, fixable sentence belongs. When `refused` is set every
    count is `0` and **nothing was retired**: a vendor outage is not a portfolio change.

    Spends the customer's own vendor quota, so it requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarAccountRefresh
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistrarAccountRefresh]:
    """Re-read one linked registrar account now.

     Asks the registrar for the account's current domain list and reconciles it: new domains appear,
    changed ones are updated, and domains the account **no longer lists** are retired.

    Then **re-reads every listed domain on its own** (expiry, lock, auto-renew, delegation) as a durable
    job, bounded per key: the account reads `importing` until it is done (`checking: true`). A flag the
    per-domain read states is never overwritten by the account listing afterwards.

    ⛔ `retired` is reported rather than swallowed. A refresh that retires forty domains is either a
    transfer the customer made or a key that has lost access, and both need saying out loud.

    ⛔ A registrar that refuses answers **200 with `refused` set**, not a 5xx. The customer's own key or
    their registrar declined — that is an answer they can act on, and an error status makes the client
    render an anonymous failure where a specific, fixable sentence belongs. When `refused` is set every
    count is `0` and **nothing was retired**: a vendor outage is not a portfolio change.

    Spends the customer's own vendor quota, so it requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrarAccountRefresh]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistrarAccountRefresh | None:
    """Re-read one linked registrar account now.

     Asks the registrar for the account's current domain list and reconciles it: new domains appear,
    changed ones are updated, and domains the account **no longer lists** are retired.

    Then **re-reads every listed domain on its own** (expiry, lock, auto-renew, delegation) as a durable
    job, bounded per key: the account reads `importing` until it is done (`checking: true`). A flag the
    per-domain read states is never overwritten by the account listing afterwards.

    ⛔ `retired` is reported rather than swallowed. A refresh that retires forty domains is either a
    transfer the customer made or a key that has lost access, and both need saying out loud.

    ⛔ A registrar that refuses answers **200 with `refused` set**, not a 5xx. The customer's own key or
    their registrar declined — that is an answer they can act on, and an error status makes the client
    render an anonymous failure where a specific, fixable sentence belongs. When `refused` is set every
    count is `0` and **nothing was retired**: a vendor outage is not a portfolio change.

    Spends the customer's own vendor quota, so it requires `connections.manage`.

    Args:
        connection_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrarAccountRefresh
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
