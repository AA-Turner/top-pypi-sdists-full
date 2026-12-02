from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.outbound_mail_state import OutboundMailState
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "get",
        "url": "/v1/outbound-mail",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> OutboundMailState | None:
    if response.status_code == 200:
        response_200 = OutboundMailState.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[OutboundMailState]:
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
) -> Response[OutboundMailState]:
    """The mail service this organisation sends through.

     Agencies and resellers send their notifications through their OWN mail provider, at their own cost.
    This returns what is attached, whether it has been verified, and the form definition for every
    provider we support.

    An organisation with nothing attached gets `account: null` and a `fallback_notice` saying in as many
    words that its mail is going out from the platform's domain on the platform's account. That sentence
    is part of the contract, not decoration: an empty state that does not say who is paying reads as
    "nothing to do here".

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OutboundMailState]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """The mail service this organisation sends through.

     Agencies and resellers send their notifications through their OWN mail provider, at their own cost.
    This returns what is attached, whether it has been verified, and the form definition for every
    provider we support.

    An organisation with nothing attached gets `account: null` and a `fallback_notice` saying in as many
    words that its mail is going out from the platform's domain on the platform's account. That sentence
    is part of the contract, not decoration: an empty state that does not say who is paying reads as
    "nothing to do here".

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OutboundMailState
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[OutboundMailState]:
    """The mail service this organisation sends through.

     Agencies and resellers send their notifications through their OWN mail provider, at their own cost.
    This returns what is attached, whether it has been verified, and the form definition for every
    provider we support.

    An organisation with nothing attached gets `account: null` and a `fallback_notice` saying in as many
    words that its mail is going out from the platform's domain on the platform's account. That sentence
    is part of the contract, not decoration: an empty state that does not say who is paying reads as
    "nothing to do here".

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OutboundMailState]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """The mail service this organisation sends through.

     Agencies and resellers send their notifications through their OWN mail provider, at their own cost.
    This returns what is attached, whether it has been verified, and the form definition for every
    provider we support.

    An organisation with nothing attached gets `account: null` and a `fallback_notice` saying in as many
    words that its mail is going out from the platform's domain on the platform's account. That sentence
    is part of the contract, not decoration: an empty state that does not say who is paying reads as
    "nothing to do here".

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OutboundMailState
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
