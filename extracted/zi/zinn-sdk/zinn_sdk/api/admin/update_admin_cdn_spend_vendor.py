from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_spend_vendor_envelope import AdminCdnSpendVendorEnvelope
from ...models.admin_cdn_spend_vendor_update import AdminCdnSpendVendorUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    vendor: str,
    *,
    body: AdminCdnSpendVendorUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/cdn-spend/vendors/{vendor}".format(
            vendor=quote(str(vendor), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSpendVendorEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSpendVendorEnvelope.from_dict(response.json())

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
) -> Response[AdminCdnSpendVendorEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendVendorUpdate,
) -> Response[AdminCdnSpendVendorEnvelope | Error]:
    """Change one pool vendor's enforce switch or account budget (staff, audit-logged).

     Requires `billing.entitlement.manage`. Audit action `cdn_spend.vendor`. `404` for a vendor with no
    budget row; `422` when nothing is sent.

    Args:
        vendor (str):
        body (AdminCdnSpendVendorUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendVendorEnvelope | Error]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendVendorUpdate,
) -> AdminCdnSpendVendorEnvelope | Error | None:
    """Change one pool vendor's enforce switch or account budget (staff, audit-logged).

     Requires `billing.entitlement.manage`. Audit action `cdn_spend.vendor`. `404` for a vendor with no
    budget row; `422` when nothing is sent.

    Args:
        vendor (str):
        body (AdminCdnSpendVendorUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendVendorEnvelope | Error
    """

    return sync_detailed(
        vendor=vendor,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendVendorUpdate,
) -> Response[AdminCdnSpendVendorEnvelope | Error]:
    """Change one pool vendor's enforce switch or account budget (staff, audit-logged).

     Requires `billing.entitlement.manage`. Audit action `cdn_spend.vendor`. `404` for a vendor with no
    budget row; `422` when nothing is sent.

    Args:
        vendor (str):
        body (AdminCdnSpendVendorUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendVendorEnvelope | Error]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendVendorUpdate,
) -> AdminCdnSpendVendorEnvelope | Error | None:
    """Change one pool vendor's enforce switch or account budget (staff, audit-logged).

     Requires `billing.entitlement.manage`. Audit action `cdn_spend.vendor`. `404` for a vendor with no
    budget row; `422` when nothing is sent.

    Args:
        vendor (str):
        body (AdminCdnSpendVendorUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendVendorEnvelope | Error
    """

    return (
        await asyncio_detailed(
            vendor=vendor,
            client=client,
            body=body,
        )
    ).parsed
