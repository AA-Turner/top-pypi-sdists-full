from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.block_mail_recipient_body import BlockMailRecipientBody
from ...models.error import Error
from ...models.mail_recipient_case import MailRecipientCase
from ...types import Response


def _get_kwargs(
    *,
    body: BlockMailRecipientBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/recipient-watch",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailRecipientCase | None:
    if response.status_code == 201:
        response_201 = MailRecipientCase.from_dict(response.json())

        return response_201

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
) -> Response[Error | MailRecipientCase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BlockMailRecipientBody,
) -> Response[Error | MailRecipientCase]:
    """Block a recipient or a whole domain for website mail and mailboxes (staff, audit-logged).

     `pattern` is one address (`name@example.com`) or a whole domain (`*@example.com`). The relay then
    refuses an AUTHENTICATED submission to it at RCPT (`550 5.7.1`), per recipient — the other
    recipients of the same message are still delivered. Applied to the relay and read back in the same
    request (`relay_state`). Requires staff + `platform.mail_relay.manage`.

    Args:
        body (BlockMailRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientCase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: BlockMailRecipientBody,
) -> Error | MailRecipientCase | None:
    """Block a recipient or a whole domain for website mail and mailboxes (staff, audit-logged).

     `pattern` is one address (`name@example.com`) or a whole domain (`*@example.com`). The relay then
    refuses an AUTHENTICATED submission to it at RCPT (`550 5.7.1`), per recipient — the other
    recipients of the same message are still delivered. Applied to the relay and read back in the same
    request (`relay_state`). Requires staff + `platform.mail_relay.manage`.

    Args:
        body (BlockMailRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientCase
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BlockMailRecipientBody,
) -> Response[Error | MailRecipientCase]:
    """Block a recipient or a whole domain for website mail and mailboxes (staff, audit-logged).

     `pattern` is one address (`name@example.com`) or a whole domain (`*@example.com`). The relay then
    refuses an AUTHENTICATED submission to it at RCPT (`550 5.7.1`), per recipient — the other
    recipients of the same message are still delivered. Applied to the relay and read back in the same
    request (`relay_state`). Requires staff + `platform.mail_relay.manage`.

    Args:
        body (BlockMailRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientCase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BlockMailRecipientBody,
) -> Error | MailRecipientCase | None:
    """Block a recipient or a whole domain for website mail and mailboxes (staff, audit-logged).

     `pattern` is one address (`name@example.com`) or a whole domain (`*@example.com`). The relay then
    refuses an AUTHENTICATED submission to it at RCPT (`550 5.7.1`), per recipient — the other
    recipients of the same message are still delivered. Applied to the relay and read back in the same
    request (`relay_state`). Requires staff + `platform.mail_relay.manage`.

    Args:
        body (BlockMailRecipientBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientCase
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
