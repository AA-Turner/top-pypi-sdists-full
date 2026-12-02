from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_provider_options import SiteProviderOptions
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_vendor: str | Unset = UNSET,
    domain: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["product_line"] = product_line

    params["cdn_vendor"] = cdn_vendor

    params["domain"] = domain

    json_subscription_id: str | Unset = UNSET
    if not isinstance(subscription_id, Unset):
        json_subscription_id = str(subscription_id)
    params["subscription_id"] = json_subscription_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/provider-options",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteProviderOptions | None:
    if response.status_code == 200:
        response_200 = SiteProviderOptions.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteProviderOptions]:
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
    product_line: str | Unset = UNSET,
    cdn_vendor: str | Unset = UNSET,
    domain: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Response[Error | SiteProviderOptions]:
    """List the options available for a new site.

     What a customer may choose on `POST /v1/sites`: `cdn_vendor` / `dns_vendor`, `stack_type` and
    `source`. The vendors are answered from the provider-account pool serving this organization — its
    own (BYO) accounts when it has any, otherwise the platform pool — so the picker can never offer a
    vendor the site would then fail to provision on. The CDN answer is `managed: false` on every line
    today, Footprint-Free included (owner ruling, 2026-09-09): the customer picks the **vendor** and the
    platform picks the **account**, spreading their sites across the pool without disclosing which
    account any of them landed on. `separates_sites` says whether a given vendor can deliver that spread
    at all, and `dns.allowed_by_cdn` carries the whole CDN→DNS pairing rule so the picker can re-filter
    without another request.

    `stacks` and `sources` answer the same question for the other two pickers — only what this
    deployment can actually build. Note there is deliberately **no** `runtime`: it is derived from the
    stack, not chosen.

    On our own fleet a Node-runtime stack (`node`, `headless_cms`) is listed only when the product line
    has a published blueprint for it — provisioning reads the Node version from that blueprint — and
    `POST /v1/sites` refuses the same stack with a `422` on `stack_type` (D26530).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_vendor (str | Unset):
        domain (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProviderOptions]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        cdn_vendor=cdn_vendor,
        domain=domain,
        subscription_id=subscription_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_vendor: str | Unset = UNSET,
    domain: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Error | SiteProviderOptions | None:
    """List the options available for a new site.

     What a customer may choose on `POST /v1/sites`: `cdn_vendor` / `dns_vendor`, `stack_type` and
    `source`. The vendors are answered from the provider-account pool serving this organization — its
    own (BYO) accounts when it has any, otherwise the platform pool — so the picker can never offer a
    vendor the site would then fail to provision on. The CDN answer is `managed: false` on every line
    today, Footprint-Free included (owner ruling, 2026-09-09): the customer picks the **vendor** and the
    platform picks the **account**, spreading their sites across the pool without disclosing which
    account any of them landed on. `separates_sites` says whether a given vendor can deliver that spread
    at all, and `dns.allowed_by_cdn` carries the whole CDN→DNS pairing rule so the picker can re-filter
    without another request.

    `stacks` and `sources` answer the same question for the other two pickers — only what this
    deployment can actually build. Note there is deliberately **no** `runtime`: it is derived from the
    stack, not chosen.

    On our own fleet a Node-runtime stack (`node`, `headless_cms`) is listed only when the product line
    has a published blueprint for it — provisioning reads the Node version from that blueprint — and
    `POST /v1/sites` refuses the same stack with a `422` on `stack_type` (D26530).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_vendor (str | Unset):
        domain (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProviderOptions
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        product_line=product_line,
        cdn_vendor=cdn_vendor,
        domain=domain,
        subscription_id=subscription_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_vendor: str | Unset = UNSET,
    domain: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Response[Error | SiteProviderOptions]:
    """List the options available for a new site.

     What a customer may choose on `POST /v1/sites`: `cdn_vendor` / `dns_vendor`, `stack_type` and
    `source`. The vendors are answered from the provider-account pool serving this organization — its
    own (BYO) accounts when it has any, otherwise the platform pool — so the picker can never offer a
    vendor the site would then fail to provision on. The CDN answer is `managed: false` on every line
    today, Footprint-Free included (owner ruling, 2026-09-09): the customer picks the **vendor** and the
    platform picks the **account**, spreading their sites across the pool without disclosing which
    account any of them landed on. `separates_sites` says whether a given vendor can deliver that spread
    at all, and `dns.allowed_by_cdn` carries the whole CDN→DNS pairing rule so the picker can re-filter
    without another request.

    `stacks` and `sources` answer the same question for the other two pickers — only what this
    deployment can actually build. Note there is deliberately **no** `runtime`: it is derived from the
    stack, not chosen.

    On our own fleet a Node-runtime stack (`node`, `headless_cms`) is listed only when the product line
    has a published blueprint for it — provisioning reads the Node version from that blueprint — and
    `POST /v1/sites` refuses the same stack with a `422` on `stack_type` (D26530).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_vendor (str | Unset):
        domain (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProviderOptions]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        product_line=product_line,
        cdn_vendor=cdn_vendor,
        domain=domain,
        subscription_id=subscription_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    product_line: str | Unset = UNSET,
    cdn_vendor: str | Unset = UNSET,
    domain: str | Unset = UNSET,
    subscription_id: UUID | Unset = UNSET,
) -> Error | SiteProviderOptions | None:
    """List the options available for a new site.

     What a customer may choose on `POST /v1/sites`: `cdn_vendor` / `dns_vendor`, `stack_type` and
    `source`. The vendors are answered from the provider-account pool serving this organization — its
    own (BYO) accounts when it has any, otherwise the platform pool — so the picker can never offer a
    vendor the site would then fail to provision on. The CDN answer is `managed: false` on every line
    today, Footprint-Free included (owner ruling, 2026-09-09): the customer picks the **vendor** and the
    platform picks the **account**, spreading their sites across the pool without disclosing which
    account any of them landed on. `separates_sites` says whether a given vendor can deliver that spread
    at all, and `dns.allowed_by_cdn` carries the whole CDN→DNS pairing rule so the picker can re-filter
    without another request.

    `stacks` and `sources` answer the same question for the other two pickers — only what this
    deployment can actually build. Note there is deliberately **no** `runtime`: it is derived from the
    stack, not chosen.

    On our own fleet a Node-runtime stack (`node`, `headless_cms`) is listed only when the product line
    has a published blueprint for it — provisioning reads the Node version from that blueprint — and
    `POST /v1/sites` refuses the same stack with a `422` on `stack_type` (D26530).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        cdn_vendor (str | Unset):
        domain (str | Unset):
        subscription_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProviderOptions
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            product_line=product_line,
            cdn_vendor=cdn_vendor,
            domain=domain,
            subscription_id=subscription_id,
        )
    ).parsed
