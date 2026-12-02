from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adopt_admin_compute_server_plesk_body import AdoptAdminComputeServerPleskBody
from ...models.adopt_admin_compute_server_plesk_response_201 import AdoptAdminComputeServerPleskResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: AdoptAdminComputeServerPleskBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/servers/{server_id}/adopt-plesk".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdoptAdminComputeServerPleskResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AdoptAdminComputeServerPleskResponse201.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdoptAdminComputeServerPleskResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdoptAdminComputeServerPleskBody,
) -> Response[AdoptAdminComputeServerPleskResponse201 | Error]:
    """Record a Plesk that is already installed on a server, unpriced.

     REHOME (case 125C): writes an ACTIVE Plesk assignment for a server where Plesk is already installed,
    at price 0, covered by an existing scheduled ad-hoc charge of the same organisation. No install run
    starts, no access is taken and nothing is added to any bill, so no sweep or invoice ever prices it.
    ⛔ `422` unless Plesk answers on the server's 8443 (through the pinned panel exit), the charge is the
    organisation's and scheduled, and the server holds no software add-on. Staff-only on `abuse.manage`;
    audit-logged (`compute.add_on.plesk_adopted`, with `covered_by`) before the row is written.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptAdminComputeServerPleskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptAdminComputeServerPleskResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdoptAdminComputeServerPleskBody,
) -> AdoptAdminComputeServerPleskResponse201 | Error | None:
    """Record a Plesk that is already installed on a server, unpriced.

     REHOME (case 125C): writes an ACTIVE Plesk assignment for a server where Plesk is already installed,
    at price 0, covered by an existing scheduled ad-hoc charge of the same organisation. No install run
    starts, no access is taken and nothing is added to any bill, so no sweep or invoice ever prices it.
    ⛔ `422` unless Plesk answers on the server's 8443 (through the pinned panel exit), the charge is the
    organisation's and scheduled, and the server holds no software add-on. Staff-only on `abuse.manage`;
    audit-logged (`compute.add_on.plesk_adopted`, with `covered_by`) before the row is written.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptAdminComputeServerPleskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptAdminComputeServerPleskResponse201 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdoptAdminComputeServerPleskBody,
) -> Response[AdoptAdminComputeServerPleskResponse201 | Error]:
    """Record a Plesk that is already installed on a server, unpriced.

     REHOME (case 125C): writes an ACTIVE Plesk assignment for a server where Plesk is already installed,
    at price 0, covered by an existing scheduled ad-hoc charge of the same organisation. No install run
    starts, no access is taken and nothing is added to any bill, so no sweep or invoice ever prices it.
    ⛔ `422` unless Plesk answers on the server's 8443 (through the pinned panel exit), the charge is the
    organisation's and scheduled, and the server holds no software add-on. Staff-only on `abuse.manage`;
    audit-logged (`compute.add_on.plesk_adopted`, with `covered_by`) before the row is written.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptAdminComputeServerPleskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptAdminComputeServerPleskResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdoptAdminComputeServerPleskBody,
) -> AdoptAdminComputeServerPleskResponse201 | Error | None:
    """Record a Plesk that is already installed on a server, unpriced.

     REHOME (case 125C): writes an ACTIVE Plesk assignment for a server where Plesk is already installed,
    at price 0, covered by an existing scheduled ad-hoc charge of the same organisation. No install run
    starts, no access is taken and nothing is added to any bill, so no sweep or invoice ever prices it.
    ⛔ `422` unless Plesk answers on the server's 8443 (through the pinned panel exit), the charge is the
    organisation's and scheduled, and the server holds no software add-on. Staff-only on `abuse.manage`;
    audit-logged (`compute.add_on.plesk_adopted`, with `covered_by`) before the row is written.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptAdminComputeServerPleskBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptAdminComputeServerPleskResponse201 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
