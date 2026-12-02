from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vendor_licence_release import VendorLicenceRelease
from ...types import Response


def _get_kwargs(
    licence_id: UUID,
    *,
    body: VendorLicenceRelease,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/vendor-licences/{licence_id}".format(
            licence_id=quote(str(licence_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VendorLicenceRelease,
) -> Response[Any | Error]:
    """Release a licence at the vendor — stops the charge (staff, audit-logged).

     ⛔ **The only operation on the platform that changes what a third party bills us.** It calls the
    vendor and, only if the vendor accepts, removes our row — that order matters, because deleting our
    row first would take the charge off the screen while the invoice kept arriving, and the screen is
    the only place anyone would notice.

    The body must restate the licence's `ip`. That is a confirmation, not redundancy: the `licenceId` in
    the path is a uuid an operator cannot check by eye, while the address is the thing they were looking
    at when they decided. A mismatch is a `409`.

    ⚠️ Releasing is **not** reversible on the same terms — re-registering is a fresh purchase at the
    current price.

    Two failure modes are distinguished rather than collapsed, because they need different actions: a
    `409` when no licence vendor is configured on this workload (nothing can be released at the vendor,
    and deleting our row alone would hide a live charge), and a `503` quoting the vendor when the vendor
    itself refuses. Requires staff + `fleet.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VendorLicenceRelease): Confirmation for a release. The `ip` must match the licence
            being released — the path carries a uuid nobody can check by eye, and this is the field an
            operator can.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        licence_id=licence_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VendorLicenceRelease,
) -> Any | Error | None:
    """Release a licence at the vendor — stops the charge (staff, audit-logged).

     ⛔ **The only operation on the platform that changes what a third party bills us.** It calls the
    vendor and, only if the vendor accepts, removes our row — that order matters, because deleting our
    row first would take the charge off the screen while the invoice kept arriving, and the screen is
    the only place anyone would notice.

    The body must restate the licence's `ip`. That is a confirmation, not redundancy: the `licenceId` in
    the path is a uuid an operator cannot check by eye, while the address is the thing they were looking
    at when they decided. A mismatch is a `409`.

    ⚠️ Releasing is **not** reversible on the same terms — re-registering is a fresh purchase at the
    current price.

    Two failure modes are distinguished rather than collapsed, because they need different actions: a
    `409` when no licence vendor is configured on this workload (nothing can be released at the vendor,
    and deleting our row alone would hide a live charge), and a `503` quoting the vendor when the vendor
    itself refuses. Requires staff + `fleet.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VendorLicenceRelease): Confirmation for a release. The `ip` must match the licence
            being released — the path carries a uuid nobody can check by eye, and this is the field an
            operator can.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        licence_id=licence_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VendorLicenceRelease,
) -> Response[Any | Error]:
    """Release a licence at the vendor — stops the charge (staff, audit-logged).

     ⛔ **The only operation on the platform that changes what a third party bills us.** It calls the
    vendor and, only if the vendor accepts, removes our row — that order matters, because deleting our
    row first would take the charge off the screen while the invoice kept arriving, and the screen is
    the only place anyone would notice.

    The body must restate the licence's `ip`. That is a confirmation, not redundancy: the `licenceId` in
    the path is a uuid an operator cannot check by eye, while the address is the thing they were looking
    at when they decided. A mismatch is a `409`.

    ⚠️ Releasing is **not** reversible on the same terms — re-registering is a fresh purchase at the
    current price.

    Two failure modes are distinguished rather than collapsed, because they need different actions: a
    `409` when no licence vendor is configured on this workload (nothing can be released at the vendor,
    and deleting our row alone would hide a live charge), and a `503` quoting the vendor when the vendor
    itself refuses. Requires staff + `fleet.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VendorLicenceRelease): Confirmation for a release. The `ip` must match the licence
            being released — the path carries a uuid nobody can check by eye, and this is the field an
            operator can.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        licence_id=licence_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    licence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: VendorLicenceRelease,
) -> Any | Error | None:
    """Release a licence at the vendor — stops the charge (staff, audit-logged).

     ⛔ **The only operation on the platform that changes what a third party bills us.** It calls the
    vendor and, only if the vendor accepts, removes our row — that order matters, because deleting our
    row first would take the charge off the screen while the invoice kept arriving, and the screen is
    the only place anyone would notice.

    The body must restate the licence's `ip`. That is a confirmation, not redundancy: the `licenceId` in
    the path is a uuid an operator cannot check by eye, while the address is the thing they were looking
    at when they decided. A mismatch is a `409`.

    ⚠️ Releasing is **not** reversible on the same terms — re-registering is a fresh purchase at the
    current price.

    Two failure modes are distinguished rather than collapsed, because they need different actions: a
    `409` when no licence vendor is configured on this workload (nothing can be released at the vendor,
    and deleting our row alone would hide a live charge), and a `503` quoting the vendor when the vendor
    itself refuses. Requires staff + `fleet.manage`.

    Args:
        licence_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VendorLicenceRelease): Confirmation for a release. The `ip` must match the licence
            being released — the path carries a uuid nobody can check by eye, and this is the field an
            operator can.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            licence_id=licence_id,
            client=client,
            body=body,
        )
    ).parsed
