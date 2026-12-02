from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_restore_result import BulkRestoreResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orgs/{org_id}/restore-sites".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkRestoreResult | Error | None:
    if response.status_code == 202:
        response_202 = BulkRestoreResult.from_dict(response.json())

        return response_202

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
) -> Response[BulkRestoreResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkRestoreResult | Error]:
    """Restore every restorable deleted site for one client.

     The single action D-W15-10b asks for, because the case it exists for is a client on the phone who
    has lost an estate — not an operator clicking forty buttons.

    ⛔ **A partial success is reported, never rolled back.** A client with forty deleted sites and one
    domain collision needs the other thirty-nine back and the one failure named, so the response carries
    both lists rather than a count or a `500`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkRestoreResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BulkRestoreResult | Error | None:
    """Restore every restorable deleted site for one client.

     The single action D-W15-10b asks for, because the case it exists for is a client on the phone who
    has lost an estate — not an operator clicking forty buttons.

    ⛔ **A partial success is reported, never rolled back.** A client with forty deleted sites and one
    domain collision needs the other thirty-nine back and the one failure named, so the response carries
    both lists rather than a count or a `500`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkRestoreResult | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[BulkRestoreResult | Error]:
    """Restore every restorable deleted site for one client.

     The single action D-W15-10b asks for, because the case it exists for is a client on the phone who
    has lost an estate — not an operator clicking forty buttons.

    ⛔ **A partial success is reported, never rolled back.** A client with forty deleted sites and one
    domain collision needs the other thirty-nine back and the one failure named, so the response carries
    both lists rather than a count or a `500`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkRestoreResult | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> BulkRestoreResult | Error | None:
    """Restore every restorable deleted site for one client.

     The single action D-W15-10b asks for, because the case it exists for is a client on the phone who
    has lost an estate — not an operator clicking forty buttons.

    ⛔ **A partial success is reported, never rolled back.** A client with forty deleted sites and one
    domain collision needs the other thirty-nine back and the one failure named, so the response carries
    both lists rather than a count or a `500`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkRestoreResult | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
