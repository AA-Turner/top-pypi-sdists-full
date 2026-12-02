from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.outbound_mail_state import OutboundMailState
from ...models.verify_outbound_mail_body import VerifyOutboundMailBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: VerifyOutboundMailBody,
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
        "url": "/v1/outbound-mail/verify",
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
    body: VerifyOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[OutboundMailState]:
    """Enter the code from the test message.

     Completes the round trip. On success the account becomes the From address for every notification
    this organisation's brand sends, and the platform stops paying for them.

    The code expires after an hour and survives five wrong attempts, after which a fresh test message is
    required. Each refusal says which of the three it is, because "that did not work" about a code with
    a TTL and an attempt limit is three problems with three different remedies.

    Args:
        org_id (UUID | Unset):
        body (VerifyOutboundMailBody):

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
    body: VerifyOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """Enter the code from the test message.

     Completes the round trip. On success the account becomes the From address for every notification
    this organisation's brand sends, and the platform stops paying for them.

    The code expires after an hour and survives five wrong attempts, after which a fresh test message is
    required. Each refusal says which of the three it is, because "that did not work" about a code with
    a TTL and an attempt limit is three problems with three different remedies.

    Args:
        org_id (UUID | Unset):
        body (VerifyOutboundMailBody):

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
    body: VerifyOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[OutboundMailState]:
    """Enter the code from the test message.

     Completes the round trip. On success the account becomes the From address for every notification
    this organisation's brand sends, and the platform stops paying for them.

    The code expires after an hour and survives five wrong attempts, after which a fresh test message is
    required. Each refusal says which of the three it is, because "that did not work" about a code with
    a TTL and an attempt limit is three problems with three different remedies.

    Args:
        org_id (UUID | Unset):
        body (VerifyOutboundMailBody):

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
    body: VerifyOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> OutboundMailState | None:
    """Enter the code from the test message.

     Completes the round trip. On success the account becomes the From address for every notification
    this organisation's brand sends, and the platform stops paying for them.

    The code expires after an hour and survives five wrong attempts, after which a fresh test message is
    required. Each refusal says which of the three it is, because "that did not work" about a code with
    a TTL and an attempt limit is three problems with three different remedies.

    Args:
        org_id (UUID | Unset):
        body (VerifyOutboundMailBody):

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
