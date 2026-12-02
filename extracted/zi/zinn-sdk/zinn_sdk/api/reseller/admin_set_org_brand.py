from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_brand import ResellerBrand
from ...models.reseller_brand_write import ResellerBrandWrite
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: ResellerBrandWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/orgs/{org_id}/brand".format(
            org_id=quote(str(org_id), safe=""),
        ),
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
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerBrandWrite,
) -> Response[Error | ResellerBrand]:
    """Set a customer's white-label brand, as staff.

     Creates or updates the customer's brand. Gated on `reseller.wholesale.manage`.

    ⛔⛔ **Unlike `PUT /v1/reseller/brand`, this is NOT refused when white-label is absent from the
    customer's plan** — and that asymmetry is deliberate. The customer-facing refusal tells them *"ask
    us to add it"*, so refusing **us** too would point that sentence at a door that does not open. The
    response reports `entitled: false` and the admin console renders it as a warning, because the honest
    failure here is a staff member believing a brand is live when the resolver will decline to serve it.

    ⛔ The same blocked fields as the customer endpoint — `panel_hostname`, `sending_domain`,
    `sending_domain_verified` — are refused with 422 here too. They are facts about the outside world
    that no editing form can establish, whoever is typing.

    Args:
        org_id (UUID):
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
    body: ResellerBrandWrite,
) -> Error | ResellerBrand | None:
    """Set a customer's white-label brand, as staff.

     Creates or updates the customer's brand. Gated on `reseller.wholesale.manage`.

    ⛔⛔ **Unlike `PUT /v1/reseller/brand`, this is NOT refused when white-label is absent from the
    customer's plan** — and that asymmetry is deliberate. The customer-facing refusal tells them *"ask
    us to add it"*, so refusing **us** too would point that sentence at a door that does not open. The
    response reports `entitled: false` and the admin console renders it as a warning, because the honest
    failure here is a staff member believing a brand is live when the resolver will decline to serve it.

    ⛔ The same blocked fields as the customer endpoint — `panel_hostname`, `sending_domain`,
    `sending_domain_verified` — are refused with 422 here too. They are facts about the outside world
    that no editing form can establish, whoever is typing.

    Args:
        org_id (UUID):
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
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerBrandWrite,
) -> Response[Error | ResellerBrand]:
    """Set a customer's white-label brand, as staff.

     Creates or updates the customer's brand. Gated on `reseller.wholesale.manage`.

    ⛔⛔ **Unlike `PUT /v1/reseller/brand`, this is NOT refused when white-label is absent from the
    customer's plan** — and that asymmetry is deliberate. The customer-facing refusal tells them *"ask
    us to add it"*, so refusing **us** too would point that sentence at a door that does not open. The
    response reports `entitled: false` and the admin console renders it as a warning, because the honest
    failure here is a staff member believing a brand is live when the resolver will decline to serve it.

    ⛔ The same blocked fields as the customer endpoint — `panel_hostname`, `sending_domain`,
    `sending_domain_verified` — are refused with 422 here too. They are facts about the outside world
    that no editing form can establish, whoever is typing.

    Args:
        org_id (UUID):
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
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerBrandWrite,
) -> Error | ResellerBrand | None:
    """Set a customer's white-label brand, as staff.

     Creates or updates the customer's brand. Gated on `reseller.wholesale.manage`.

    ⛔⛔ **Unlike `PUT /v1/reseller/brand`, this is NOT refused when white-label is absent from the
    customer's plan** — and that asymmetry is deliberate. The customer-facing refusal tells them *"ask
    us to add it"*, so refusing **us** too would point that sentence at a door that does not open. The
    response reports `entitled: false` and the admin console renders it as a warning, because the honest
    failure here is a staff member believing a brand is live when the resolver will decline to serve it.

    ⛔ The same blocked fields as the customer endpoint — `panel_hostname`, `sending_domain`,
    `sending_domain_verified` — are refused with 422 here too. They are facts about the outside world
    that no editing form can establish, whoever is typing.

    Args:
        org_id (UUID):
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
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
