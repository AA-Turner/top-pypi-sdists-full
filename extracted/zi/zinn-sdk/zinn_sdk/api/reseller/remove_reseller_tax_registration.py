from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_tax_registration_removal_envelope import ResellerTaxRegistrationRemovalEnvelope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    registration_id: UUID,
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
        "method": "delete",
        "url": "/v1/reseller/tax-registrations/{registration_id}".format(
            registration_id=quote(str(registration_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerTaxRegistrationRemovalEnvelope | None:
    if response.status_code == 200:
        response_200 = ResellerTaxRegistrationRemovalEnvelope.from_dict(response.json())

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
) -> Response[Error | ResellerTaxRegistrationRemovalEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerTaxRegistrationRemovalEnvelope]:
    """End or remove one of your VAT registrations.

     A registration that has not started yet is **deleted**; one that is or has been in force is
    **ended** today, and `outcome` says which happened. Ending rather than deleting is not a nicety:
    invoices already issued froze your number and their tax treatment at the moment of issue, and a VAT
    return for that period is computed from rows that reference this one. Requires `reseller.manage`.

    Args:
        registration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerTaxRegistrationRemovalEnvelope]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerTaxRegistrationRemovalEnvelope | None:
    """End or remove one of your VAT registrations.

     A registration that has not started yet is **deleted**; one that is or has been in force is
    **ended** today, and `outcome` says which happened. Ending rather than deleting is not a nicety:
    invoices already issued froze your number and their tax treatment at the moment of issue, and a VAT
    return for that period is computed from rows that reference this one. Requires `reseller.manage`.

    Args:
        registration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerTaxRegistrationRemovalEnvelope
    """

    return sync_detailed(
        registration_id=registration_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerTaxRegistrationRemovalEnvelope]:
    """End or remove one of your VAT registrations.

     A registration that has not started yet is **deleted**; one that is or has been in force is
    **ended** today, and `outcome` says which happened. Ending rather than deleting is not a nicety:
    invoices already issued froze your number and their tax treatment at the moment of issue, and a VAT
    return for that period is computed from rows that reference this one. Requires `reseller.manage`.

    Args:
        registration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerTaxRegistrationRemovalEnvelope]
    """

    kwargs = _get_kwargs(
        registration_id=registration_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    registration_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerTaxRegistrationRemovalEnvelope | None:
    """End or remove one of your VAT registrations.

     A registration that has not started yet is **deleted**; one that is or has been in force is
    **ended** today, and `outcome` says which happened. Ending rather than deleting is not a nicety:
    invoices already issued froze your number and their tax treatment at the moment of issue, and a VAT
    return for that period is computed from rows that reference this one. Requires `reseller.manage`.

    Args:
        registration_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerTaxRegistrationRemovalEnvelope
    """

    return (
        await asyncio_detailed(
            registration_id=registration_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
