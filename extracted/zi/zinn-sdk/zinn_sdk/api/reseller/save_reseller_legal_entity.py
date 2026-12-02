from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_legal_entity import ResellerLegalEntity
from ...models.reseller_legal_entity_envelope import ResellerLegalEntityEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerLegalEntity,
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
        "url": "/v1/reseller/legal-entity",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerLegalEntityEnvelope | None:
    if response.status_code == 200:
        response_200 = ResellerLegalEntityEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ResellerLegalEntityEnvelope.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | ResellerLegalEntityEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLegalEntity,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerLegalEntityEnvelope]:
    """Save the company details your clients' invoices are issued under.

     Creates the entity the first time and updates it afterwards — never a second row. `number_prefix` is
    **globally unique across every company on the platform** because it is what keeps two issuers'
    invoice numbers apart, so a value already in use is a 409; and it **freezes once an invoice has been
    issued** under this company, because releasing it would let the next taker mint numbers you have
    already issued. Everything else stays editable — a company that moves office must be able to say so.
    Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLegalEntity): The reseller's own issuing company. ⛔ There is deliberately no
            field for "is this the platform default" or "whose entity is this" — both are set by the
            engine, and a reseller row that claimed to be the platform default would stop every Zinn®
            invoice.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerLegalEntityEnvelope]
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
    body: ResellerLegalEntity,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerLegalEntityEnvelope | None:
    """Save the company details your clients' invoices are issued under.

     Creates the entity the first time and updates it afterwards — never a second row. `number_prefix` is
    **globally unique across every company on the platform** because it is what keeps two issuers'
    invoice numbers apart, so a value already in use is a 409; and it **freezes once an invoice has been
    issued** under this company, because releasing it would let the next taker mint numbers you have
    already issued. Everything else stays editable — a company that moves office must be able to say so.
    Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLegalEntity): The reseller's own issuing company. ⛔ There is deliberately no
            field for "is this the platform default" or "whose entity is this" — both are set by the
            engine, and a reseller row that claimed to be the platform default would stop every Zinn®
            invoice.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerLegalEntityEnvelope
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerLegalEntity,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerLegalEntityEnvelope]:
    """Save the company details your clients' invoices are issued under.

     Creates the entity the first time and updates it afterwards — never a second row. `number_prefix` is
    **globally unique across every company on the platform** because it is what keeps two issuers'
    invoice numbers apart, so a value already in use is a 409; and it **freezes once an invoice has been
    issued** under this company, because releasing it would let the next taker mint numbers you have
    already issued. Everything else stays editable — a company that moves office must be able to say so.
    Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLegalEntity): The reseller's own issuing company. ⛔ There is deliberately no
            field for "is this the platform default" or "whose entity is this" — both are set by the
            engine, and a reseller row that claimed to be the platform default would stop every Zinn®
            invoice.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerLegalEntityEnvelope]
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
    body: ResellerLegalEntity,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerLegalEntityEnvelope | None:
    """Save the company details your clients' invoices are issued under.

     Creates the entity the first time and updates it afterwards — never a second row. `number_prefix` is
    **globally unique across every company on the platform** because it is what keeps two issuers'
    invoice numbers apart, so a value already in use is a 409; and it **freezes once an invoice has been
    issued** under this company, because releasing it would let the next taker mint numbers you have
    already issued. Everything else stays editable — a company that moves office must be able to say so.
    Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerLegalEntity): The reseller's own issuing company. ⛔ There is deliberately no
            field for "is this the platform default" or "whose entity is this" — both are set by the
            engine, and a reseller row that claimed to be the platform default would stop every Zinn®
            invoice.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerLegalEntityEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
