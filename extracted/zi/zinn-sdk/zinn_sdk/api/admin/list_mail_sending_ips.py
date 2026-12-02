from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_sending_ip_list import MailSendingIpList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/sending-ips",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailSendingIpList | None:
    if response.status_code == 200:
        response_200 = MailSendingIpList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailSendingIpList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailSendingIpList]:
    """The mail relay's sending addresses, warm-up stages and reputation readings (staff).

     Every sending address the relay declares, with its warm-up stage, reverse DNS (intended and
    observed), blocklist listings (each list verified against its own test entry) and the last seven
    days of what the receivers reported: messages, DMARC failures and complaints. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSendingIpList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailSendingIpList | None:
    """The mail relay's sending addresses, warm-up stages and reputation readings (staff).

     Every sending address the relay declares, with its warm-up stage, reverse DNS (intended and
    observed), blocklist listings (each list verified against its own test entry) and the last seven
    days of what the receivers reported: messages, DMARC failures and complaints. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSendingIpList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailSendingIpList]:
    """The mail relay's sending addresses, warm-up stages and reputation readings (staff).

     Every sending address the relay declares, with its warm-up stage, reverse DNS (intended and
    observed), blocklist listings (each list verified against its own test entry) and the last seven
    days of what the receivers reported: messages, DMARC failures and complaints. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSendingIpList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailSendingIpList | None:
    """The mail relay's sending addresses, warm-up stages and reputation readings (staff).

     Every sending address the relay declares, with its warm-up stage, reverse DNS (intended and
    observed), blocklist listings (each list verified against its own test entry) and the last seven
    days of what the receivers reported: messages, DMARC failures and complaints. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSendingIpList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
