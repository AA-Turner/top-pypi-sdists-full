from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_forwarder import MailForwarder
from ...models.mail_forwarder_create import MailForwarderCreate
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
    *,
    body: MailForwarderCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services/{mail_service_id}/forwarders".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailForwarder | None:
    if response.status_code == 201:
        response_201 = MailForwarder.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailForwarder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailForwarderCreate,
) -> Response[Error | MailForwarder]:
    """Forward an address, a catch-all, or a whole domain.

     `source` is required for `mailbox` and **ignored** for `catchall`/`wildcard`, where the whole domain
    is the source — so it may be omitted for those rather than sending a value the backend discards.
    Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailForwarderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailForwarder]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailForwarderCreate,
) -> Error | MailForwarder | None:
    """Forward an address, a catch-all, or a whole domain.

     `source` is required for `mailbox` and **ignored** for `catchall`/`wildcard`, where the whole domain
    is the source — so it may be omitted for those rather than sending a value the backend discards.
    Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailForwarderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailForwarder
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailForwarderCreate,
) -> Response[Error | MailForwarder]:
    """Forward an address, a catch-all, or a whole domain.

     `source` is required for `mailbox` and **ignored** for `catchall`/`wildcard`, where the whole domain
    is the source — so it may be omitted for those rather than sending a value the backend discards.
    Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailForwarderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailForwarder]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailForwarderCreate,
) -> Error | MailForwarder | None:
    """Forward an address, a catch-all, or a whole domain.

     `source` is required for `mailbox` and **ignored** for `catchall`/`wildcard`, where the whole domain
    is the source — so it may be omitted for those rather than sending a value the backend discards.
    Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailForwarderCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailForwarder
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            body=body,
        )
    ).parsed
