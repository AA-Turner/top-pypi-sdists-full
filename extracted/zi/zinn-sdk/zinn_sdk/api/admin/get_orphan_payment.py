from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_orphan_payment_response_200 import GetOrphanPaymentResponse200
from ...types import Response


def _get_kwargs(
    orphan_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orphan-payments/{orphan_id}".format(
            orphan_id=quote(str(orphan_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetOrphanPaymentResponse200 | None:
    if response.status_code == 200:
        response_200 = GetOrphanPaymentResponse200.from_dict(response.json())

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
) -> Response[Error | GetOrphanPaymentResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetOrphanPaymentResponse200]:
    """One unmatched payment (staff).

     Requires staff + `billing.payment.manage`.

    Args:
        orphan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetOrphanPaymentResponse200]
    """

    kwargs = _get_kwargs(
        orphan_id=orphan_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetOrphanPaymentResponse200 | None:
    """One unmatched payment (staff).

     Requires staff + `billing.payment.manage`.

    Args:
        orphan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetOrphanPaymentResponse200
    """

    return sync_detailed(
        orphan_id=orphan_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetOrphanPaymentResponse200]:
    """One unmatched payment (staff).

     Requires staff + `billing.payment.manage`.

    Args:
        orphan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetOrphanPaymentResponse200]
    """

    kwargs = _get_kwargs(
        orphan_id=orphan_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetOrphanPaymentResponse200 | None:
    """One unmatched payment (staff).

     Requires staff + `billing.payment.manage`.

    Args:
        orphan_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetOrphanPaymentResponse200
    """

    return (
        await asyncio_detailed(
            orphan_id=orphan_id,
            client=client,
        )
    ).parsed
