from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_vendor_policy import ResellerVendorPolicy
from ...models.reseller_vendor_policy_write import ResellerVendorPolicyWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerVendorPolicyWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/reseller/vendor-policy",
        "params": params,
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
    *,
    client: AuthenticatedClient | Client,
    body: ResellerVendorPolicyWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerVendorPolicy]:
    """Switch between your own vendor keys and Zinn®'s metered pool.

     `own_keys` runs your clients' SEO and indexing lookups on credentials you connect yourself, and
    nothing is metered against you here. `platform_pool` runs them on Zinn®'s accounts against the
    monthly allowance in your programme; when that allowance is spent, further **paid** checks pause for
    your clients until the month rolls or the pool is raised — nothing is cancelled, no history is lost,
    and your clients keep seeing the last reading already paid for. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerVendorPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerVendorPolicyWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerVendorPolicy | None:
    """Switch between your own vendor keys and Zinn®'s metered pool.

     `own_keys` runs your clients' SEO and indexing lookups on credentials you connect yourself, and
    nothing is metered against you here. `platform_pool` runs them on Zinn®'s accounts against the
    monthly allowance in your programme; when that allowance is spent, further **paid** checks pause for
    your clients until the month rolls or the pool is raised — nothing is cancelled, no history is lost,
    and your clients keep seeing the last reading already paid for. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerVendorPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerVendorPolicyWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerVendorPolicy]:
    """Switch between your own vendor keys and Zinn®'s metered pool.

     `own_keys` runs your clients' SEO and indexing lookups on credentials you connect yourself, and
    nothing is metered against you here. `platform_pool` runs them on Zinn®'s accounts against the
    monthly allowance in your programme; when that allowance is spent, further **paid** checks pause for
    your clients until the month rolls or the pool is raised — nothing is cancelled, no history is lost,
    and your clients keep seeing the last reading already paid for. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerVendorPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerVendorPolicyWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerVendorPolicy | None:
    """Switch between your own vendor keys and Zinn®'s metered pool.

     `own_keys` runs your clients' SEO and indexing lookups on credentials you connect yourself, and
    nothing is metered against you here. `platform_pool` runs them on Zinn®'s accounts against the
    monthly allowance in your programme; when that allowance is spent, further **paid** checks pause for
    your clients until the month rolls or the pool is raised — nothing is cancelled, no history is lost,
    and your clients keep seeing the last reading already paid for. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerVendorPolicyWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
