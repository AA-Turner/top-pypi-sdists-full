from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_vendor_policy import ResellerVendorPolicy
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/reseller/vendor-policy",
        "params": params,
    }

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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerVendorPolicy]:
    """Whose SEO data accounts your clients' checks run on.

     Your choice of running client SEO and indexing data on your **own** Majestic / DataForSEO keys —
    which costs you nothing with us — or on Zinn®'s accounts as a metered monthly add-on.
    `client_overrides` lists every one of your clients with the cap you have set for them; a client you
    have never touched appears with `daily_lookup_cap: null`, meaning they get whatever their plan
    grants. `monthly_pool_micros` is read-only: it is a commercial term of your programme, and `null`
    means no pool has been set at all — which is **unbounded**, not zero. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerVendorPolicy | None:
    """Whose SEO data accounts your clients' checks run on.

     Your choice of running client SEO and indexing data on your **own** Majestic / DataForSEO keys —
    which costs you nothing with us — or on Zinn®'s accounts as a metered monthly add-on.
    `client_overrides` lists every one of your clients with the cap you have set for them; a client you
    have never touched appears with `daily_lookup_cap: null`, meaning they get whatever their plan
    grants. `monthly_pool_micros` is read-only: it is a commercial term of your programme, and `null`
    means no pool has been set at all — which is **unbounded**, not zero. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerVendorPolicy]:
    """Whose SEO data accounts your clients' checks run on.

     Your choice of running client SEO and indexing data on your **own** Majestic / DataForSEO keys —
    which costs you nothing with us — or on Zinn®'s accounts as a metered monthly add-on.
    `client_overrides` lists every one of your clients with the cap you have set for them; a client you
    have never touched appears with `daily_lookup_cap: null`, meaning they get whatever their plan
    grants. `monthly_pool_micros` is read-only: it is a commercial term of your programme, and `null`
    means no pool has been set at all — which is **unbounded**, not zero. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerVendorPolicy]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerVendorPolicy | None:
    """Whose SEO data accounts your clients' checks run on.

     Your choice of running client SEO and indexing data on your **own** Majestic / DataForSEO keys —
    which costs you nothing with us — or on Zinn®'s accounts as a metered monthly add-on.
    `client_overrides` lists every one of your clients with the cap you have set for them; a client you
    have never touched appears with `daily_lookup_cap: null`, meaning they get whatever their plan
    grants. `monthly_pool_micros` is read-only: it is a commercial term of your programme, and `null`
    means no pool has been set at all — which is **unbounded**, not zero. Requires `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerVendorPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
