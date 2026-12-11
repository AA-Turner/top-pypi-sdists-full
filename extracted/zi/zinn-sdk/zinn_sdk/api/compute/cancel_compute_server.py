from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server import ComputeServer
from ...models.compute_server_cancel_request import ComputeServerCancelRequest
from ...models.compute_server_renewal import ComputeServerRenewal
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerCancelRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/cancel".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServer | ComputeServerRenewal | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerRenewal.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = ComputeServer.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[ComputeServer | ComputeServerRenewal | Error]:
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
    body: ComputeServerCancelRequest | Unset = UNSET,
) -> Response[ComputeServer | ComputeServerRenewal | Error]:
    """Retire a server at the provider.

     **A scheduled retirement, not an immediate deletion, and a client MUST say so.** The machine keeps
    running until the term already paid for runs out; the provider then powers it down 24 hours later
    and deletes it after a further six days. The response carries `renews_at`, which is the date that
    countdown starts from - a "Cancel" button that silently means "in 31 days" is worse than no button
    at all.

    The row is deliberately **not** marked terminated: it is still a working machine the customer is
    entitled to use, and marking it otherwise would strip every control off a server they are still
    paying for.

    Requires `sites.view` **and** `sites.delete` - ending a machine is a different order of trust from
    paying for one.
    A `failed` order that was never built and never billed, where ONE fresh supplier read finds no
    machine (its vendor id answers not-found, or with no vendor id no live machine carries the order's
    name), is closed instead: the row moves to `terminated` with no supplier write and no money, audited
    as `compute.server.close_failed`, and the answer is `202` with the server. An unreadable supplier
    refuses with `422` (`refusal.compute.voidSupplierUnreadable`). Idempotent: repeating the cancel on
    an order this path already closed answers the same `202` with the server, with no second audit row
    and no supplier call.

    **Sites on the server (P3-003).** Cancelling a server takes every site on it with it. While any live
    site is on the server, the request is refused with **422** (`refusal.compute.cancelServerWithSites`,
    naming the sites) unless `confirm` is the server's exact name. With no sites on it, `confirm` is not
    needed. Where cancelling destroys the machine at once, every site on it is scheduled for deletion in
    the same request (owner answer 2026-12-03, one go); a site that cannot be scheduled refuses the
    whole cancel with 409 naming the site and why, before the machine is touched.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCancelRequest | Unset): P3-003. `confirm` is the server's exact `name`,
            checked server-side. Required only while live sites are on the server; without it (or with
            a different name) the cancel is refused with 422 `refusal.compute.cancelServerWithSites`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | ComputeServerRenewal | Error]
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
    body: ComputeServerCancelRequest | Unset = UNSET,
) -> ComputeServer | ComputeServerRenewal | Error | None:
    """Retire a server at the provider.

     **A scheduled retirement, not an immediate deletion, and a client MUST say so.** The machine keeps
    running until the term already paid for runs out; the provider then powers it down 24 hours later
    and deletes it after a further six days. The response carries `renews_at`, which is the date that
    countdown starts from - a "Cancel" button that silently means "in 31 days" is worse than no button
    at all.

    The row is deliberately **not** marked terminated: it is still a working machine the customer is
    entitled to use, and marking it otherwise would strip every control off a server they are still
    paying for.

    Requires `sites.view` **and** `sites.delete` - ending a machine is a different order of trust from
    paying for one.
    A `failed` order that was never built and never billed, where ONE fresh supplier read finds no
    machine (its vendor id answers not-found, or with no vendor id no live machine carries the order's
    name), is closed instead: the row moves to `terminated` with no supplier write and no money, audited
    as `compute.server.close_failed`, and the answer is `202` with the server. An unreadable supplier
    refuses with `422` (`refusal.compute.voidSupplierUnreadable`). Idempotent: repeating the cancel on
    an order this path already closed answers the same `202` with the server, with no second audit row
    and no supplier call.

    **Sites on the server (P3-003).** Cancelling a server takes every site on it with it. While any live
    site is on the server, the request is refused with **422** (`refusal.compute.cancelServerWithSites`,
    naming the sites) unless `confirm` is the server's exact name. With no sites on it, `confirm` is not
    needed. Where cancelling destroys the machine at once, every site on it is scheduled for deletion in
    the same request (owner answer 2026-12-03, one go); a site that cannot be scheduled refuses the
    whole cancel with 409 naming the site and why, before the machine is touched.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCancelRequest | Unset): P3-003. `confirm` is the server's exact `name`,
            checked server-side. Required only while live sites are on the server; without it (or with
            a different name) the cancel is refused with 422 `refusal.compute.cancelServerWithSites`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | ComputeServerRenewal | Error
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
    body: ComputeServerCancelRequest | Unset = UNSET,
) -> Response[ComputeServer | ComputeServerRenewal | Error]:
    """Retire a server at the provider.

     **A scheduled retirement, not an immediate deletion, and a client MUST say so.** The machine keeps
    running until the term already paid for runs out; the provider then powers it down 24 hours later
    and deletes it after a further six days. The response carries `renews_at`, which is the date that
    countdown starts from - a "Cancel" button that silently means "in 31 days" is worse than no button
    at all.

    The row is deliberately **not** marked terminated: it is still a working machine the customer is
    entitled to use, and marking it otherwise would strip every control off a server they are still
    paying for.

    Requires `sites.view` **and** `sites.delete` - ending a machine is a different order of trust from
    paying for one.
    A `failed` order that was never built and never billed, where ONE fresh supplier read finds no
    machine (its vendor id answers not-found, or with no vendor id no live machine carries the order's
    name), is closed instead: the row moves to `terminated` with no supplier write and no money, audited
    as `compute.server.close_failed`, and the answer is `202` with the server. An unreadable supplier
    refuses with `422` (`refusal.compute.voidSupplierUnreadable`). Idempotent: repeating the cancel on
    an order this path already closed answers the same `202` with the server, with no second audit row
    and no supplier call.

    **Sites on the server (P3-003).** Cancelling a server takes every site on it with it. While any live
    site is on the server, the request is refused with **422** (`refusal.compute.cancelServerWithSites`,
    naming the sites) unless `confirm` is the server's exact name. With no sites on it, `confirm` is not
    needed. Where cancelling destroys the machine at once, every site on it is scheduled for deletion in
    the same request (owner answer 2026-12-03, one go); a site that cannot be scheduled refuses the
    whole cancel with 409 naming the site and why, before the machine is touched.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCancelRequest | Unset): P3-003. `confirm` is the server's exact `name`,
            checked server-side. Required only while live sites are on the server; without it (or with
            a different name) the cancel is refused with 422 `refusal.compute.cancelServerWithSites`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | ComputeServerRenewal | Error]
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
    body: ComputeServerCancelRequest | Unset = UNSET,
) -> ComputeServer | ComputeServerRenewal | Error | None:
    """Retire a server at the provider.

     **A scheduled retirement, not an immediate deletion, and a client MUST say so.** The machine keeps
    running until the term already paid for runs out; the provider then powers it down 24 hours later
    and deletes it after a further six days. The response carries `renews_at`, which is the date that
    countdown starts from - a "Cancel" button that silently means "in 31 days" is worse than no button
    at all.

    The row is deliberately **not** marked terminated: it is still a working machine the customer is
    entitled to use, and marking it otherwise would strip every control off a server they are still
    paying for.

    Requires `sites.view` **and** `sites.delete` - ending a machine is a different order of trust from
    paying for one.
    A `failed` order that was never built and never billed, where ONE fresh supplier read finds no
    machine (its vendor id answers not-found, or with no vendor id no live machine carries the order's
    name), is closed instead: the row moves to `terminated` with no supplier write and no money, audited
    as `compute.server.close_failed`, and the answer is `202` with the server. An unreadable supplier
    refuses with `422` (`refusal.compute.voidSupplierUnreadable`). Idempotent: repeating the cancel on
    an order this path already closed answers the same `202` with the server, with no second audit row
    and no supplier call.

    **Sites on the server (P3-003).** Cancelling a server takes every site on it with it. While any live
    site is on the server, the request is refused with **422** (`refusal.compute.cancelServerWithSites`,
    naming the sites) unless `confirm` is the server's exact name. With no sites on it, `confirm` is not
    needed. Where cancelling destroys the machine at once, every site on it is scheduled for deletion in
    the same request (owner answer 2026-12-03, one go); a site that cannot be scheduled refuses the
    whole cancel with 409 naming the site and why, before the machine is touched.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCancelRequest | Unset): P3-003. `confirm` is the server's exact `name`,
            checked server-side. Required only while live sites are on the server; without it (or with
            a different name) the cancel is refused with 422 `refusal.compute.cancelServerWithSites`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | ComputeServerRenewal | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
