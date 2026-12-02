from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_tax_registration import ResellerTaxRegistration
from ...models.reseller_tax_registration_envelope import ResellerTaxRegistrationEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerTaxRegistration,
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
        "url": "/v1/reseller/tax-registrations",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerTaxRegistrationEnvelope | None:
    if response.status_code == 201:
        response_201 = ResellerTaxRegistrationEnvelope.from_dict(response.json())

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
) -> Response[Error | ResellerTaxRegistrationEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerTaxRegistration,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerTaxRegistrationEnvelope]:
    """Add one of your VAT registrations.

     **This starts charging VAT immediately.** There is no "record the number but do not charge yet"
    state: the registration row *is* the switch, so from `effective_from` your clients are charged at
    the rate for the supply and your number is printed on their invoices. The number is yours and the
    liability is yours — we do not hold it for approval. We check only that the value could be a VAT
    number at all; we do not verify it exists. Two registrations in force for one jurisdiction at once
    is a 422, because the rate charged would then depend on row order rather than on a decision — end
    the old one first. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerTaxRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerTaxRegistrationEnvelope]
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
    body: ResellerTaxRegistration,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerTaxRegistrationEnvelope | None:
    """Add one of your VAT registrations.

     **This starts charging VAT immediately.** There is no "record the number but do not charge yet"
    state: the registration row *is* the switch, so from `effective_from` your clients are charged at
    the rate for the supply and your number is printed on their invoices. The number is yours and the
    liability is yours — we do not hold it for approval. We check only that the value could be a VAT
    number at all; we do not verify it exists. Two registrations in force for one jurisdiction at once
    is a 422, because the rate charged would then depend on row order rather than on a decision — end
    the old one first. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerTaxRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerTaxRegistrationEnvelope
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerTaxRegistration,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerTaxRegistrationEnvelope]:
    """Add one of your VAT registrations.

     **This starts charging VAT immediately.** There is no "record the number but do not charge yet"
    state: the registration row *is* the switch, so from `effective_from` your clients are charged at
    the rate for the supply and your number is printed on their invoices. The number is yours and the
    liability is yours — we do not hold it for approval. We check only that the value could be a VAT
    number at all; we do not verify it exists. Two registrations in force for one jurisdiction at once
    is a 422, because the rate charged would then depend on row order rather than on a decision — end
    the old one first. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerTaxRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerTaxRegistrationEnvelope]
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
    body: ResellerTaxRegistration,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerTaxRegistrationEnvelope | None:
    """Add one of your VAT registrations.

     **This starts charging VAT immediately.** There is no "record the number but do not charge yet"
    state: the registration row *is* the switch, so from `effective_from` your clients are charged at
    the rate for the supply and your number is printed on their invoices. The number is yours and the
    liability is yours — we do not hold it for approval. We check only that the value could be a VAT
    number at all; we do not verify it exists. Two registrations in force for one jurisdiction at once
    is a 422, because the rate charged would then depend on row order rather than on a decision — end
    the old one first. Requires `reseller.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerTaxRegistration):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerTaxRegistrationEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
