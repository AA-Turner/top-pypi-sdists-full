from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deindex_isolation import DeindexIsolation
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    isolation_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/deindex-isolations/{isolation_id}/undo".format(
            isolation_id=quote(str(isolation_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeindexIsolation | Error | None:
    if response.status_code == 200:
        response_200 = DeindexIsolation.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeindexIsolation | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    isolation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeindexIsolation | Error]:
    """Put an isolated site back into link placement.

     Restores exactly the before state; undoing an isolation already undone changes nothing. Audit-
    logged. Gated on `sites.groups.manage`; 404 for another tenant's row.

    Args:
        isolation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexIsolation | Error]
    """

    kwargs = _get_kwargs(
        isolation_id=isolation_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    isolation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DeindexIsolation | Error | None:
    """Put an isolated site back into link placement.

     Restores exactly the before state; undoing an isolation already undone changes nothing. Audit-
    logged. Gated on `sites.groups.manage`; 404 for another tenant's row.

    Args:
        isolation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexIsolation | Error
    """

    return sync_detailed(
        isolation_id=isolation_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    isolation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DeindexIsolation | Error]:
    """Put an isolated site back into link placement.

     Restores exactly the before state; undoing an isolation already undone changes nothing. Audit-
    logged. Gated on `sites.groups.manage`; 404 for another tenant's row.

    Args:
        isolation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeindexIsolation | Error]
    """

    kwargs = _get_kwargs(
        isolation_id=isolation_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    isolation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DeindexIsolation | Error | None:
    """Put an isolated site back into link placement.

     Restores exactly the before state; undoing an isolation already undone changes nothing. Audit-
    logged. Gated on `sites.groups.manage`; 404 for another tenant's row.

    Args:
        isolation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeindexIsolation | Error
    """

    return (
        await asyncio_detailed(
            isolation_id=isolation_id,
            client=client,
        )
    ).parsed
