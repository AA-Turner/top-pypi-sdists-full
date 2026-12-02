from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.holder_verification_list import HolderVerificationList
from ...models.list_holder_verifications_state import ListHolderVerificationsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    state: ListHolderVerificationsState | Unset = ListHolderVerificationsState.OPEN,
    domain_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_domain_id: str | Unset = UNSET
    if not isinstance(domain_id, Unset):
        json_domain_id = str(domain_id)
    params["domain_id"] = json_domain_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/holder-verifications",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerificationList | None:
    if response.status_code == 200:
        response_200 = HolderVerificationList.from_dict(response.json())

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
) -> Response[Error | HolderVerificationList]:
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
    state: ListHolderVerificationsState | Unset = ListHolderVerificationsState.OPEN,
    domain_id: UUID | Unset = UNSET,
) -> Response[Error | HolderVerificationList]:
    """The caller's nic.at holder verifications, soonest deadline first.

     nic.at (the `.at` registry) can ask the holder of a `.at` domain to prove who they are under the EU
    NIS2 directive: an ID card or passport plus proof of address for a person, or a company-register
    extract for an organisation, within **21 days**. After that the registry suspends the domain
    (`serverHold`) and may cancel it. Each item is one such request on one of your domains. `state=open`
    (the default) returns only cases still running; `state=all` includes closed ones. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListHolderVerificationsState | Unset):  Default: ListHolderVerificationsState.OPEN.
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        state=state,
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListHolderVerificationsState | Unset = ListHolderVerificationsState.OPEN,
    domain_id: UUID | Unset = UNSET,
) -> Error | HolderVerificationList | None:
    """The caller's nic.at holder verifications, soonest deadline first.

     nic.at (the `.at` registry) can ask the holder of a `.at` domain to prove who they are under the EU
    NIS2 directive: an ID card or passport plus proof of address for a person, or a company-register
    extract for an organisation, within **21 days**. After that the registry suspends the domain
    (`serverHold`) and may cancel it. Each item is one such request on one of your domains. `state=open`
    (the default) returns only cases still running; `state=all` includes closed ones. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListHolderVerificationsState | Unset):  Default: ListHolderVerificationsState.OPEN.
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        state=state,
        domain_id=domain_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListHolderVerificationsState | Unset = ListHolderVerificationsState.OPEN,
    domain_id: UUID | Unset = UNSET,
) -> Response[Error | HolderVerificationList]:
    """The caller's nic.at holder verifications, soonest deadline first.

     nic.at (the `.at` registry) can ask the holder of a `.at` domain to prove who they are under the EU
    NIS2 directive: an ID card or passport plus proof of address for a person, or a company-register
    extract for an organisation, within **21 days**. After that the registry suspends the domain
    (`serverHold`) and may cancel it. Each item is one such request on one of your domains. `state=open`
    (the default) returns only cases still running; `state=all` includes closed ones. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListHolderVerificationsState | Unset):  Default: ListHolderVerificationsState.OPEN.
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationList]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        state=state,
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListHolderVerificationsState | Unset = ListHolderVerificationsState.OPEN,
    domain_id: UUID | Unset = UNSET,
) -> Error | HolderVerificationList | None:
    """The caller's nic.at holder verifications, soonest deadline first.

     nic.at (the `.at` registry) can ask the holder of a `.at` domain to prove who they are under the EU
    NIS2 directive: an ID card or passport plus proof of address for a person, or a company-register
    extract for an organisation, within **21 days**. After that the registry suspends the domain
    (`serverHold`) and may cancel it. Each item is one such request on one of your domains. `state=open`
    (the default) returns only cases still running; `state=all` includes closed ones. Requires
    `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListHolderVerificationsState | Unset):  Default: ListHolderVerificationsState.OPEN.
        domain_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            state=state,
            domain_id=domain_id,
        )
    ).parsed
