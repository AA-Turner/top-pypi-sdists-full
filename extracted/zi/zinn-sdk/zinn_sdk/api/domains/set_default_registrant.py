from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.default_registrant_envelope import DefaultRegistrantEnvelope
from ...models.error import Error
from ...models.registrant import Registrant
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: Registrant,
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
        "url": "/v1/domains/default-registrant",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DefaultRegistrantEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = DefaultRegistrantEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[DefaultRegistrantEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Registrant,
    org_id: UUID | Unset = UNSET,
) -> Response[DefaultRegistrantEnvelope | Error]:
    """Set the owner the organization's new domains are registered to.

     Replaces the organization's default registrant. Checkout refuses a basket that registers or
    transfers a domain with `422 REGISTRANT_REQUIRED` while the organization has no complete default and
    the request names no `registrant`, so this is how an integration sets it ahead of buying.

    **Never rewrites an existing domain.** A default already recorded as the owner of a domain is kept
    as it is and a new record becomes the default; change an existing domain's owner with
    `updateDomainContact`, which drives the registrar. The phone is stored in the EPP `+CC.NUMBER` form
    and must carry its country code. Requires `billing.payment.manage` — the permission that places an
    order.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Registrant): Who a domain is registered to — the ICANN registrant (docs/803).
            Validated as a registrar would: every field except `org_name` and `state` is required,
            `country` is ISO 3166-1 alpha-2, and `phone` must be international with its country code.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DefaultRegistrantEnvelope | Error]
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
    body: Registrant,
    org_id: UUID | Unset = UNSET,
) -> DefaultRegistrantEnvelope | Error | None:
    """Set the owner the organization's new domains are registered to.

     Replaces the organization's default registrant. Checkout refuses a basket that registers or
    transfers a domain with `422 REGISTRANT_REQUIRED` while the organization has no complete default and
    the request names no `registrant`, so this is how an integration sets it ahead of buying.

    **Never rewrites an existing domain.** A default already recorded as the owner of a domain is kept
    as it is and a new record becomes the default; change an existing domain's owner with
    `updateDomainContact`, which drives the registrar. The phone is stored in the EPP `+CC.NUMBER` form
    and must carry its country code. Requires `billing.payment.manage` — the permission that places an
    order.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Registrant): Who a domain is registered to — the ICANN registrant (docs/803).
            Validated as a registrar would: every field except `org_name` and `state` is required,
            `country` is ISO 3166-1 alpha-2, and `phone` must be international with its country code.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DefaultRegistrantEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: Registrant,
    org_id: UUID | Unset = UNSET,
) -> Response[DefaultRegistrantEnvelope | Error]:
    """Set the owner the organization's new domains are registered to.

     Replaces the organization's default registrant. Checkout refuses a basket that registers or
    transfers a domain with `422 REGISTRANT_REQUIRED` while the organization has no complete default and
    the request names no `registrant`, so this is how an integration sets it ahead of buying.

    **Never rewrites an existing domain.** A default already recorded as the owner of a domain is kept
    as it is and a new record becomes the default; change an existing domain's owner with
    `updateDomainContact`, which drives the registrar. The phone is stored in the EPP `+CC.NUMBER` form
    and must carry its country code. Requires `billing.payment.manage` — the permission that places an
    order.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Registrant): Who a domain is registered to — the ICANN registrant (docs/803).
            Validated as a registrar would: every field except `org_name` and `state` is required,
            `country` is ISO 3166-1 alpha-2, and `phone` must be international with its country code.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DefaultRegistrantEnvelope | Error]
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
    body: Registrant,
    org_id: UUID | Unset = UNSET,
) -> DefaultRegistrantEnvelope | Error | None:
    """Set the owner the organization's new domains are registered to.

     Replaces the organization's default registrant. Checkout refuses a basket that registers or
    transfers a domain with `422 REGISTRANT_REQUIRED` while the organization has no complete default and
    the request names no `registrant`, so this is how an integration sets it ahead of buying.

    **Never rewrites an existing domain.** A default already recorded as the owner of a domain is kept
    as it is and a new record becomes the default; change an existing domain's owner with
    `updateDomainContact`, which drives the registrar. The phone is stored in the EPP `+CC.NUMBER` form
    and must carry its country code. Requires `billing.payment.manage` — the permission that places an
    order.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (Registrant): Who a domain is registered to — the ICANN registrant (docs/803).
            Validated as a registrar would: every field except `org_name` and `state` is required,
            `country` is ISO 3166-1 alpha-2, and `phone` must be international with its country code.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DefaultRegistrantEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
