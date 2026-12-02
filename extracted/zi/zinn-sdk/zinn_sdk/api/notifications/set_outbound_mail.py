from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.outbound_mail_state import OutboundMailState
from ...models.set_outbound_mail_body import SetOutboundMailBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SetOutboundMailBody,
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
        "url": "/v1/outbound-mail",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: SetOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[OutboundMailState]:
    """Attach or replace this organisation's own mail service.

     PUT rather than POST because a From header is singular: an organisation has exactly one sending
    service, and the commonest reason to be on this screen is switching provider.

    The credential is write-only. It goes straight to the secret vault and the row keeps only a pointer;
    it is never returned by any endpoint in any state.

    Attaching does NOT switch the sender. A new or replaced credential resets the account to
    `unverified`, and only a completed round trip - a real test message, and the code out of it - makes
    it the From address. A provider that accepts a message and then bounces it is indistinguishable from
    a working one at the moment of the call, so acceptance is not proof.

    Args:
        org_id (UUID | Unset):
        body (SetOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OutboundMailState]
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
    body: SetOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """Attach or replace this organisation's own mail service.

     PUT rather than POST because a From header is singular: an organisation has exactly one sending
    service, and the commonest reason to be on this screen is switching provider.

    The credential is write-only. It goes straight to the secret vault and the row keeps only a pointer;
    it is never returned by any endpoint in any state.

    Attaching does NOT switch the sender. A new or replaced credential resets the account to
    `unverified`, and only a completed round trip - a real test message, and the code out of it - makes
    it the From address. A provider that accepts a message and then bounces it is indistinguishable from
    a working one at the moment of the call, so acceptance is not proof.

    Args:
        org_id (UUID | Unset):
        body (SetOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OutboundMailState
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[OutboundMailState]:
    """Attach or replace this organisation's own mail service.

     PUT rather than POST because a From header is singular: an organisation has exactly one sending
    service, and the commonest reason to be on this screen is switching provider.

    The credential is write-only. It goes straight to the secret vault and the row keeps only a pointer;
    it is never returned by any endpoint in any state.

    Attaching does NOT switch the sender. A new or replaced credential resets the account to
    `unverified`, and only a completed round trip - a real test message, and the code out of it - makes
    it the From address. A provider that accepts a message and then bounces it is indistinguishable from
    a working one at the moment of the call, so acceptance is not proof.

    Args:
        org_id (UUID | Unset):
        body (SetOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[OutboundMailState]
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
    body: SetOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """Attach or replace this organisation's own mail service.

     PUT rather than POST because a From header is singular: an organisation has exactly one sending
    service, and the commonest reason to be on this screen is switching provider.

    The credential is write-only. It goes straight to the secret vault and the row keeps only a pointer;
    it is never returned by any endpoint in any state.

    Attaching does NOT switch the sender. A new or replaced credential resets the account to
    `unverified`, and only a completed round trip - a real test message, and the code out of it - makes
    it the From address. A provider that accepts a message and then bounces it is indistinguishable from
    a working one at the moment of the call, so acceptance is not proof.

    Args:
        org_id (UUID | Unset):
        body (SetOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        OutboundMailState
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
