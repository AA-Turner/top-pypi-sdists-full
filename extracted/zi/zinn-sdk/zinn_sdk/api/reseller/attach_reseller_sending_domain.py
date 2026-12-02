from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_sending_domain import BrandSendingDomain
from ...models.brand_sending_domain_write import BrandSendingDomainWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BrandSendingDomainWrite,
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
        "method": "post",
        "url": "/v1/reseller/brand/sending-domain",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BrandSendingDomain | Error | None:
    if response.status_code == 201:
        response_201 = BrandSendingDomain.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[BrandSendingDomain | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BrandSendingDomainWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandSendingDomain | Error]:
    """Send your clients' e-mail from your own domain.

     Registers a sending domain and returns the DNS records to publish. Requires `reseller.manage`.

    ⛔ **This is the largest single white-label leak and no template change could close it.** Everything
    inside a notification was already resolved to your brand — the name, the call-to-action link — while
    the envelope still read `Zinn Digital® Billing <billing@zinndigital.com>`, which is the line your
    client actually looks at.

    ⛔ Attaching does **not** switch the sender. Publish the records, then call `/verify`; only a
    successful verification moves your mail onto your domain, because mail from an unverified domain
    does not arrive.

    A domain is already attached ⇒ `409`. Remove it first — replacing it silently would orphan the
    previous one at the provider.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandSendingDomainWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSendingDomain | Error]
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
    body: BrandSendingDomainWrite,
    org_id: UUID | Unset = UNSET,
) -> BrandSendingDomain | Error | None:
    """Send your clients' e-mail from your own domain.

     Registers a sending domain and returns the DNS records to publish. Requires `reseller.manage`.

    ⛔ **This is the largest single white-label leak and no template change could close it.** Everything
    inside a notification was already resolved to your brand — the name, the call-to-action link — while
    the envelope still read `Zinn Digital® Billing <billing@zinndigital.com>`, which is the line your
    client actually looks at.

    ⛔ Attaching does **not** switch the sender. Publish the records, then call `/verify`; only a
    successful verification moves your mail onto your domain, because mail from an unverified domain
    does not arrive.

    A domain is already attached ⇒ `409`. Remove it first — replacing it silently would orphan the
    previous one at the provider.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandSendingDomainWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSendingDomain | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BrandSendingDomainWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandSendingDomain | Error]:
    """Send your clients' e-mail from your own domain.

     Registers a sending domain and returns the DNS records to publish. Requires `reseller.manage`.

    ⛔ **This is the largest single white-label leak and no template change could close it.** Everything
    inside a notification was already resolved to your brand — the name, the call-to-action link — while
    the envelope still read `Zinn Digital® Billing <billing@zinndigital.com>`, which is the line your
    client actually looks at.

    ⛔ Attaching does **not** switch the sender. Publish the records, then call `/verify`; only a
    successful verification moves your mail onto your domain, because mail from an unverified domain
    does not arrive.

    A domain is already attached ⇒ `409`. Remove it first — replacing it silently would orphan the
    previous one at the provider.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandSendingDomainWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSendingDomain | Error]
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
    body: BrandSendingDomainWrite,
    org_id: UUID | Unset = UNSET,
) -> BrandSendingDomain | Error | None:
    """Send your clients' e-mail from your own domain.

     Registers a sending domain and returns the DNS records to publish. Requires `reseller.manage`.

    ⛔ **This is the largest single white-label leak and no template change could close it.** Everything
    inside a notification was already resolved to your brand — the name, the call-to-action link — while
    the envelope still read `Zinn Digital® Billing <billing@zinndigital.com>`, which is the line your
    client actually looks at.

    ⛔ Attaching does **not** switch the sender. Publish the records, then call `/verify`; only a
    successful verification moves your mail onto your domain, because mail from an unverified domain
    does not arrive.

    A domain is already attached ⇒ `409`. Remove it first — replacing it silently would orphan the
    previous one at the provider.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BrandSendingDomainWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSendingDomain | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
