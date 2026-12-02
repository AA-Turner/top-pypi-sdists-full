from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_client_vendor_write import ResellerClientVendorWrite
from ...models.reseller_vendor_policy import ResellerVendorPolicy
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: ResellerClientVendorWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/reseller/vendor-policy/clients/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerVendorPolicy | None:
    if response.status_code == 200:
        response_200 = ResellerVendorPolicy.from_dict(response.json())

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
) -> Response[Error | ResellerVendorPolicy]:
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
    body: ResellerClientVendorWrite,
) -> Response[Error | ResellerVendorPolicy]:
    """Cap or pause one client's paid data checks.

     Per-client control inside your own pool. `daily_lookup_cap` can only ever **reduce** what that
    client's plan already grants — a number above their plan allowance has no effect, because the
    smaller of the two is what is applied. `billed_data_enabled: false` stops that client drawing on
    your pool at all; their plan, their sites and their history are untouched and they still see
    readings already paid for. An org id that is not one of your clients is a 404. Requires
    `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientVendorWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientVendorWrite,
) -> Error | ResellerVendorPolicy | None:
    """Cap or pause one client's paid data checks.

     Per-client control inside your own pool. `daily_lookup_cap` can only ever **reduce** what that
    client's plan already grants — a number above their plan allowance has no effect, because the
    smaller of the two is what is applied. `billed_data_enabled: false` stops that client drawing on
    your pool at all; their plan, their sites and their history are untouched and they still see
    readings already paid for. An org id that is not one of your clients is a 404. Requires
    `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientVendorWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientVendorWrite,
) -> Response[Error | ResellerVendorPolicy]:
    """Cap or pause one client's paid data checks.

     Per-client control inside your own pool. `daily_lookup_cap` can only ever **reduce** what that
    client's plan already grants — a number above their plan allowance has no effect, because the
    smaller of the two is what is applied. `billed_data_enabled: false` stops that client drawing on
    your pool at all; their plan, their sites and their history are untouched and they still see
    readings already paid for. An org id that is not one of your clients is a 404. Requires
    `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientVendorWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientVendorWrite,
) -> Error | ResellerVendorPolicy | None:
    """Cap or pause one client's paid data checks.

     Per-client control inside your own pool. `daily_lookup_cap` can only ever **reduce** what that
    client's plan already grants — a number above their plan allowance has no effect, because the
    smaller of the two is what is applied. `billed_data_enabled: false` stops that client drawing on
    your pool at all; their plan, their sites and their history are untouched and they still see
    readings already paid for. An org id that is not one of your clients is a 404. Requires
    `reseller.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientVendorWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
