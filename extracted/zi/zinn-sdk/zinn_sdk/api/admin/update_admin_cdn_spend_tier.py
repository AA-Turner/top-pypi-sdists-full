from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_spend_tier_envelope import AdminCdnSpendTierEnvelope
from ...models.admin_cdn_spend_tier_update import AdminCdnSpendTierUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: AdminCdnSpendTierUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/cdn-spend/tiers/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSpendTierEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSpendTierEnvelope.from_dict(response.json())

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
) -> Response[AdminCdnSpendTierEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendTierUpdate,
) -> Response[AdminCdnSpendTierEnvelope | Error]:
    """Re-price one CDN top-up tier or the Premium CDN overage block (staff, audit-logged).

     Requires `billing.entitlement.manage`. DAY-0816: the Premium CDN overage block is the
    `premium_overage` row; the pass reads it on every charge, so a new price applies from the next
    block. `active` is not editable here (the overage row is never an offered top-up). Audit action
    `cdn_spend.tier` with the before and after. `404` for an unknown code; `422` when nothing is sent or
    a value is out of range.

    Args:
        code (str):
        body (AdminCdnSpendTierUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendTierEnvelope | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendTierUpdate,
) -> AdminCdnSpendTierEnvelope | Error | None:
    """Re-price one CDN top-up tier or the Premium CDN overage block (staff, audit-logged).

     Requires `billing.entitlement.manage`. DAY-0816: the Premium CDN overage block is the
    `premium_overage` row; the pass reads it on every charge, so a new price applies from the next
    block. `active` is not editable here (the overage row is never an offered top-up). Audit action
    `cdn_spend.tier` with the before and after. `404` for an unknown code; `422` when nothing is sent or
    a value is out of range.

    Args:
        code (str):
        body (AdminCdnSpendTierUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendTierEnvelope | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendTierUpdate,
) -> Response[AdminCdnSpendTierEnvelope | Error]:
    """Re-price one CDN top-up tier or the Premium CDN overage block (staff, audit-logged).

     Requires `billing.entitlement.manage`. DAY-0816: the Premium CDN overage block is the
    `premium_overage` row; the pass reads it on every charge, so a new price applies from the next
    block. `active` is not editable here (the overage row is never an offered top-up). Audit action
    `cdn_spend.tier` with the before and after. `404` for an unknown code; `422` when nothing is sent or
    a value is out of range.

    Args:
        code (str):
        body (AdminCdnSpendTierUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendTierEnvelope | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCdnSpendTierUpdate,
) -> AdminCdnSpendTierEnvelope | Error | None:
    """Re-price one CDN top-up tier or the Premium CDN overage block (staff, audit-logged).

     Requires `billing.entitlement.manage`. DAY-0816: the Premium CDN overage block is the
    `premium_overage` row; the pass reads it on every charge, so a new price applies from the next
    block. `active` is not editable here (the overage row is never an offered top-up). Audit action
    `cdn_spend.tier` with the before and after. `404` for an unknown code; `422` when nothing is sent or
    a value is out of range.

    Args:
        code (str):
        body (AdminCdnSpendTierUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendTierEnvelope | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
