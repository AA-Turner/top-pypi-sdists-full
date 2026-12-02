from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_sender import EmailMarketingSender
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sender_id: UUID,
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
        "method": "post",
        "url": "/v1/email-marketing/senders/{sender_id}/verify".format(
            sender_id=quote(str(sender_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingSender | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingSender.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingSender | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSender | Error]:
    """Prove a sending connection works, without sending anything.

     Gated on `email_marketing.manage`. Starts a durable check (connect, TLS, log in, quit) and answers
    `202` with the connection in `verifying`; read the list for `verified` or `failing` with a sentence
    in `status_detail`. A host that resolves to a private or reserved address is refused without
    connecting.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSender | Error]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSender | Error | None:
    """Prove a sending connection works, without sending anything.

     Gated on `email_marketing.manage`. Starts a durable check (connect, TLS, log in, quit) and answers
    `202` with the connection in `verifying`; read the list for `verified` or `failing` with a sentence
    in `status_detail`. A host that resolves to a private or reserved address is refused without
    connecting.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSender | Error
    """

    return sync_detailed(
        sender_id=sender_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSender | Error]:
    """Prove a sending connection works, without sending anything.

     Gated on `email_marketing.manage`. Starts a durable check (connect, TLS, log in, quit) and answers
    `202` with the connection in `verifying`; read the list for `verified` or `failing` with a sentence
    in `status_detail`. A host that resolves to a private or reserved address is refused without
    connecting.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSender | Error]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSender | Error | None:
    """Prove a sending connection works, without sending anything.

     Gated on `email_marketing.manage`. Starts a durable check (connect, TLS, log in, quit) and answers
    `202` with the connection in `verifying`; read the list for `verified` or `failing` with a sentence
    in `status_detail`. A host that resolves to a private or reserved address is refused without
    connecting.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSender | Error
    """

    return (
        await asyncio_detailed(
            sender_id=sender_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
