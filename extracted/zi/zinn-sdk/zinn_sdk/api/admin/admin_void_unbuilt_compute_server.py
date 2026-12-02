from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_void_unbuilt_compute_server_body import AdminVoidUnbuiltComputeServerBody
from ...models.admin_void_unbuilt_compute_server_response_200 import AdminVoidUnbuiltComputeServerResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: AdminVoidUnbuiltComputeServerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/servers/{server_id}/void-unbuilt".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVoidUnbuiltComputeServerResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminVoidUnbuiltComputeServerResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminVoidUnbuiltComputeServerResponse200 | Error]:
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
    body: AdminVoidUnbuiltComputeServerBody,
) -> Response[AdminVoidUnbuiltComputeServerResponse200 | Error]:
    """Staff void a cloud server that was paid for but never built.

     DAY-0364/DAY-0429. Staff-only on `billing.refund` (it returns money); audit-logged
    (`compute.server.void_unbuilt`) in the same transaction as the change. Makes ONE fresh READ at the
    supplier (never a cancel or delete): only a definite not-found proceeds. Hours not yet settled are
    voided (never billed); money already taken for this server is returned as Zinn® credit to the SAME
    purse it came from (trial credit stays trial credit), in integer minor units, with no "credit added"
    mail. The row becomes `failed` with the `build_never_built_not_charged` notice, so the customer sees
    "We could not build this server. You have not been charged for it." Idempotent: a second call
    answers `200` with `already: true` and returns nothing twice. ⛔ `422` on a server ever seen running
    at the supplier (`refusal.compute.voidEverSeenRunning`), one not recorded as missing
    (`refusal.compute.voidNotMissing`), one already `terminated` (`refusal.compute.alreadyRemoved`), a
    fenced organisation without `allow_fenced_org` (`refusal.compute.voidFencedOrg`), a machine the
    supplier still has (`refusal.compute.voidMachineExists`) and a supplier answer that is not a
    definite not-found (`refusal.compute.voidSupplierUnreadable`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminVoidUnbuiltComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVoidUnbuiltComputeServerResponse200 | Error]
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
    body: AdminVoidUnbuiltComputeServerBody,
) -> AdminVoidUnbuiltComputeServerResponse200 | Error | None:
    """Staff void a cloud server that was paid for but never built.

     DAY-0364/DAY-0429. Staff-only on `billing.refund` (it returns money); audit-logged
    (`compute.server.void_unbuilt`) in the same transaction as the change. Makes ONE fresh READ at the
    supplier (never a cancel or delete): only a definite not-found proceeds. Hours not yet settled are
    voided (never billed); money already taken for this server is returned as Zinn® credit to the SAME
    purse it came from (trial credit stays trial credit), in integer minor units, with no "credit added"
    mail. The row becomes `failed` with the `build_never_built_not_charged` notice, so the customer sees
    "We could not build this server. You have not been charged for it." Idempotent: a second call
    answers `200` with `already: true` and returns nothing twice. ⛔ `422` on a server ever seen running
    at the supplier (`refusal.compute.voidEverSeenRunning`), one not recorded as missing
    (`refusal.compute.voidNotMissing`), one already `terminated` (`refusal.compute.alreadyRemoved`), a
    fenced organisation without `allow_fenced_org` (`refusal.compute.voidFencedOrg`), a machine the
    supplier still has (`refusal.compute.voidMachineExists`) and a supplier answer that is not a
    definite not-found (`refusal.compute.voidSupplierUnreadable`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminVoidUnbuiltComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVoidUnbuiltComputeServerResponse200 | Error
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
    body: AdminVoidUnbuiltComputeServerBody,
) -> Response[AdminVoidUnbuiltComputeServerResponse200 | Error]:
    """Staff void a cloud server that was paid for but never built.

     DAY-0364/DAY-0429. Staff-only on `billing.refund` (it returns money); audit-logged
    (`compute.server.void_unbuilt`) in the same transaction as the change. Makes ONE fresh READ at the
    supplier (never a cancel or delete): only a definite not-found proceeds. Hours not yet settled are
    voided (never billed); money already taken for this server is returned as Zinn® credit to the SAME
    purse it came from (trial credit stays trial credit), in integer minor units, with no "credit added"
    mail. The row becomes `failed` with the `build_never_built_not_charged` notice, so the customer sees
    "We could not build this server. You have not been charged for it." Idempotent: a second call
    answers `200` with `already: true` and returns nothing twice. ⛔ `422` on a server ever seen running
    at the supplier (`refusal.compute.voidEverSeenRunning`), one not recorded as missing
    (`refusal.compute.voidNotMissing`), one already `terminated` (`refusal.compute.alreadyRemoved`), a
    fenced organisation without `allow_fenced_org` (`refusal.compute.voidFencedOrg`), a machine the
    supplier still has (`refusal.compute.voidMachineExists`) and a supplier answer that is not a
    definite not-found (`refusal.compute.voidSupplierUnreadable`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminVoidUnbuiltComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVoidUnbuiltComputeServerResponse200 | Error]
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
    body: AdminVoidUnbuiltComputeServerBody,
) -> AdminVoidUnbuiltComputeServerResponse200 | Error | None:
    """Staff void a cloud server that was paid for but never built.

     DAY-0364/DAY-0429. Staff-only on `billing.refund` (it returns money); audit-logged
    (`compute.server.void_unbuilt`) in the same transaction as the change. Makes ONE fresh READ at the
    supplier (never a cancel or delete): only a definite not-found proceeds. Hours not yet settled are
    voided (never billed); money already taken for this server is returned as Zinn® credit to the SAME
    purse it came from (trial credit stays trial credit), in integer minor units, with no "credit added"
    mail. The row becomes `failed` with the `build_never_built_not_charged` notice, so the customer sees
    "We could not build this server. You have not been charged for it." Idempotent: a second call
    answers `200` with `already: true` and returns nothing twice. ⛔ `422` on a server ever seen running
    at the supplier (`refusal.compute.voidEverSeenRunning`), one not recorded as missing
    (`refusal.compute.voidNotMissing`), one already `terminated` (`refusal.compute.alreadyRemoved`), a
    fenced organisation without `allow_fenced_org` (`refusal.compute.voidFencedOrg`), a machine the
    supplier still has (`refusal.compute.voidMachineExists`) and a supplier answer that is not a
    definite not-found (`refusal.compute.voidSupplierUnreadable`).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminVoidUnbuiltComputeServerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVoidUnbuiltComputeServerResponse200 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
