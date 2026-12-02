from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoicing_profile import AgencyInvoicingProfile
from ...models.agency_invoicing_profile_update import AgencyInvoicingProfileUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AgencyInvoicingProfileUpdate,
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
        "url": "/v1/agency-invoicing/profile",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoicingProfile | Error | None:
    if response.status_code == 200:
        response_200 = AgencyInvoicingProfile.from_dict(response.json())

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
) -> Response[AgencyInvoicingProfile | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyInvoicingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoicingProfile | Error]:
    """Change your invoicing identity or defaults.

     ⛔ `next_number` is deliberately NOT settable. Rewinding a sequence would mint a duplicate number for
    a document already in a client's hands; advancing it leaves a gap a tax authority will ask about.
    Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyInvoicingProfileUpdate): ⛔ `next_number` is deliberately absent — see the read
            schema.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicingProfile | Error]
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
    body: AgencyInvoicingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoicingProfile | Error | None:
    """Change your invoicing identity or defaults.

     ⛔ `next_number` is deliberately NOT settable. Rewinding a sequence would mint a duplicate number for
    a document already in a client's hands; advancing it leaves a gap a tax authority will ask about.
    Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyInvoicingProfileUpdate): ⛔ `next_number` is deliberately absent — see the read
            schema.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicingProfile | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgencyInvoicingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoicingProfile | Error]:
    """Change your invoicing identity or defaults.

     ⛔ `next_number` is deliberately NOT settable. Rewinding a sequence would mint a duplicate number for
    a document already in a client's hands; advancing it leaves a gap a tax authority will ask about.
    Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyInvoicingProfileUpdate): ⛔ `next_number` is deliberately absent — see the read
            schema.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicingProfile | Error]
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
    body: AgencyInvoicingProfileUpdate,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoicingProfile | Error | None:
    """Change your invoicing identity or defaults.

     ⛔ `next_number` is deliberately NOT settable. Rewinding a sequence would mint a duplicate number for
    a document already in a client's hands; advancing it leaves a gap a tax authority will ask about.
    Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyInvoicingProfileUpdate): ⛔ `next_number` is deliberately absent — see the read
            schema.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicingProfile | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
