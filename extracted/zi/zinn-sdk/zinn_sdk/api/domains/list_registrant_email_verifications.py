from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registrant_email_verification_list import RegistrantEmailVerificationList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    domain_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_domain_id: str | Unset = UNSET
    if not isinstance(domain_id, Unset):
        json_domain_id = str(domain_id)
    params["domain_id"] = json_domain_id

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/registrant-email-verifications",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistrantEmailVerificationList | None:
    if response.status_code == 200:
        response_200 = RegistrantEmailVerificationList.from_dict(response.json())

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
) -> Response[Error | RegistrantEmailVerificationList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | RegistrantEmailVerificationList]:
    """The caller's domains whose registrant email address is not yet confirmed.

     ICANN requires the registrar to confirm a generic-TLD registrant's email address: it mails the
    registrant a link, and a name whose address is not confirmed by the deadline is suspended by the
    registry. Each item is one of your domains still waiting, with the address the link went to and the
    deadline. Read from what the registrar reported at its last check (every 6 hours, `checked_at`),
    soonest deadline first, at most 200 items. A confirmed address leaves the list at the next check.
    Requires `sites.view`. Scoped to the caller's OWN orgs (direct memberships, or the API key's org),
    or to the one org the request names in `X-Zinn-Org`: a parent or reseller org is never shown a
    client org's notice unless it acts in that client org.

    Args:
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrantEmailVerificationList]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    domain_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | RegistrantEmailVerificationList | None:
    """The caller's domains whose registrant email address is not yet confirmed.

     ICANN requires the registrar to confirm a generic-TLD registrant's email address: it mails the
    registrant a link, and a name whose address is not confirmed by the deadline is suspended by the
    registry. Each item is one of your domains still waiting, with the address the link went to and the
    deadline. Read from what the registrar reported at its last check (every 6 hours, `checked_at`),
    soonest deadline first, at most 200 items. A confirmed address leaves the list at the next check.
    Requires `sites.view`. Scoped to the caller's OWN orgs (direct memberships, or the API key's org),
    or to the one org the request names in `X-Zinn-Org`: a parent or reseller org is never shown a
    client org's notice unless it acts in that client org.

    Args:
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrantEmailVerificationList
    """

    return sync_detailed(
        client=client,
        domain_id=domain_id,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    domain_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | RegistrantEmailVerificationList]:
    """The caller's domains whose registrant email address is not yet confirmed.

     ICANN requires the registrar to confirm a generic-TLD registrant's email address: it mails the
    registrant a link, and a name whose address is not confirmed by the deadline is suspended by the
    registry. Each item is one of your domains still waiting, with the address the link went to and the
    deadline. Read from what the registrar reported at its last check (every 6 hours, `checked_at`),
    soonest deadline first, at most 200 items. A confirmed address leaves the list at the next check.
    Requires `sites.view`. Scoped to the caller's OWN orgs (direct memberships, or the API key's org),
    or to the one org the request names in `X-Zinn-Org`: a parent or reseller org is never shown a
    client org's notice unless it acts in that client org.

    Args:
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistrantEmailVerificationList]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    domain_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | RegistrantEmailVerificationList | None:
    """The caller's domains whose registrant email address is not yet confirmed.

     ICANN requires the registrar to confirm a generic-TLD registrant's email address: it mails the
    registrant a link, and a name whose address is not confirmed by the deadline is suspended by the
    registry. Each item is one of your domains still waiting, with the address the link went to and the
    deadline. Read from what the registrar reported at its last check (every 6 hours, `checked_at`),
    soonest deadline first, at most 200 items. A confirmed address leaves the list at the next check.
    Requires `sites.view`. Scoped to the caller's OWN orgs (direct memberships, or the API key's org),
    or to the one org the request names in `X-Zinn-Org`: a parent or reseller org is never shown a
    client org's notice unless it acts in that client org.

    Args:
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistrantEmailVerificationList
    """

    return (
        await asyncio_detailed(
            client=client,
            domain_id=domain_id,
            org_id=org_id,
        )
    ).parsed
