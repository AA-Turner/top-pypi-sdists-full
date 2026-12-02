from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_brand import ResellerBrand
from ...models.reseller_brand_write import ResellerBrandWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerBrandWrite,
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
        "method": "put",
        "url": "/v1/reseller/brand",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ResellerBrand | None:
    if response.status_code == 200:
        response_200 = ResellerBrand.from_dict(response.json())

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
) -> Response[Error | ResellerBrand]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerBrand]:
    """Set the identity your clients see.

     Creates or updates your brand. Requires `reseller.manage` — reading your brand is a view permission;
    changing what every one of your clients sees is not.

    ⛔ **This endpoint is why white-label was unreachable until 2026-08-16.** The resolver, the
    entitlement gate, the org-tree walk, the e-mail path and the panel painting were all built and
    correct, and nothing anywhere could create the row they all read — `Brand` held zero rows across the
    estate.

    ⛔ `panel_hostname`, `sending_domain` and `sending_domain_verified` are **refused here, with a
    sentence saying why**, rather than ignored. All three are facts about the outside world this
    endpoint cannot establish: a hostname nobody serves is a link to nowhere, an unverified sending
    domain does not deliver, and a verified flag a customer can set is a wish rather than a
    verification.

    Refused with 422 when white-label is not on your plan — storing a brand the resolver would decline
    to serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerBrandWrite): The parts of a brand a reseller authors. ⛔ `panel_hostname`,
            `sending_domain`, `sending_domain_verified` and `logo_url` are deliberately absent — see
            the endpoint description. The logo has its own door: `POST /v1/branding/logo`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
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
    body: ResellerBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerBrand | None:
    """Set the identity your clients see.

     Creates or updates your brand. Requires `reseller.manage` — reading your brand is a view permission;
    changing what every one of your clients sees is not.

    ⛔ **This endpoint is why white-label was unreachable until 2026-08-16.** The resolver, the
    entitlement gate, the org-tree walk, the e-mail path and the panel painting were all built and
    correct, and nothing anywhere could create the row they all read — `Brand` held zero rows across the
    estate.

    ⛔ `panel_hostname`, `sending_domain` and `sending_domain_verified` are **refused here, with a
    sentence saying why**, rather than ignored. All three are facts about the outside world this
    endpoint cannot establish: a hostname nobody serves is a link to nowhere, an unverified sending
    domain does not deliver, and a verified flag a customer can set is a wish rather than a
    verification.

    Refused with 422 when white-label is not on your plan — storing a brand the resolver would decline
    to serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerBrandWrite): The parts of a brand a reseller authors. ⛔ `panel_hostname`,
            `sending_domain`, `sending_domain_verified` and `logo_url` are deliberately absent — see
            the endpoint description. The logo has its own door: `POST /v1/branding/logo`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerBrand]:
    """Set the identity your clients see.

     Creates or updates your brand. Requires `reseller.manage` — reading your brand is a view permission;
    changing what every one of your clients sees is not.

    ⛔ **This endpoint is why white-label was unreachable until 2026-08-16.** The resolver, the
    entitlement gate, the org-tree walk, the e-mail path and the panel painting were all built and
    correct, and nothing anywhere could create the row they all read — `Brand` held zero rows across the
    estate.

    ⛔ `panel_hostname`, `sending_domain` and `sending_domain_verified` are **refused here, with a
    sentence saying why**, rather than ignored. All three are facts about the outside world this
    endpoint cannot establish: a hostname nobody serves is a link to nowhere, an unverified sending
    domain does not deliver, and a verified flag a customer can set is a wish rather than a
    verification.

    Refused with 422 when white-label is not on your plan — storing a brand the resolver would decline
    to serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerBrandWrite): The parts of a brand a reseller authors. ⛔ `panel_hostname`,
            `sending_domain`, `sending_domain_verified` and `logo_url` are deliberately absent — see
            the endpoint description. The logo has its own door: `POST /v1/branding/logo`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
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
    body: ResellerBrandWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerBrand | None:
    """Set the identity your clients see.

     Creates or updates your brand. Requires `reseller.manage` — reading your brand is a view permission;
    changing what every one of your clients sees is not.

    ⛔ **This endpoint is why white-label was unreachable until 2026-08-16.** The resolver, the
    entitlement gate, the org-tree walk, the e-mail path and the panel painting were all built and
    correct, and nothing anywhere could create the row they all read — `Brand` held zero rows across the
    estate.

    ⛔ `panel_hostname`, `sending_domain` and `sending_domain_verified` are **refused here, with a
    sentence saying why**, rather than ignored. All three are facts about the outside world this
    endpoint cannot establish: a hostname nobody serves is a link to nowhere, an unverified sending
    domain does not deliver, and a verified flag a customer can set is a wish rather than a
    verification.

    Refused with 422 when white-label is not on your plan — storing a brand the resolver would decline
    to serve is configuration that silently does nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerBrandWrite): The parts of a brand a reseller authors. ⛔ `panel_hostname`,
            `sending_domain`, `sending_domain_verified` and `logo_url` are deliberately absent — see
            the endpoint description. The logo has its own door: `POST /v1/branding/logo`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
