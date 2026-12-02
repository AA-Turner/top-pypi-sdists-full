from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_sending_ip import MailSendingIp
from ...models.mail_sending_ip_stage_update import MailSendingIpStageUpdate
from ...types import Response


def _get_kwargs(
    address: str,
    *,
    body: MailSendingIpStageUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/sending-ips/{address}/stage".format(
            address=quote(str(address), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailSendingIp | None:
    if response.status_code == 200:
        response_200 = MailSendingIp.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | MailSendingIp]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    address: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailSendingIpStageUpdate,
) -> Response[Error | MailSendingIp]:
    """Move a sending address along the warm-up ladder (staff, audit-logged).

     One rung at a time: cold → warming → warm, any → held (a reason is required), held → cold. Promotion
    to warming or warm is refused (`409`) for an address that is listed on a blocklist, has never been
    checked, or whose observed reverse DNS does not match its name. Requires staff +
    `platform.mail_relay.manage`.

    Args:
        address (str):
        body (MailSendingIpStageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSendingIp]
    """

    kwargs = _get_kwargs(
        address=address,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    address: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailSendingIpStageUpdate,
) -> Error | MailSendingIp | None:
    """Move a sending address along the warm-up ladder (staff, audit-logged).

     One rung at a time: cold → warming → warm, any → held (a reason is required), held → cold. Promotion
    to warming or warm is refused (`409`) for an address that is listed on a blocklist, has never been
    checked, or whose observed reverse DNS does not match its name. Requires staff +
    `platform.mail_relay.manage`.

    Args:
        address (str):
        body (MailSendingIpStageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSendingIp
    """

    return sync_detailed(
        address=address,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    address: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailSendingIpStageUpdate,
) -> Response[Error | MailSendingIp]:
    """Move a sending address along the warm-up ladder (staff, audit-logged).

     One rung at a time: cold → warming → warm, any → held (a reason is required), held → cold. Promotion
    to warming or warm is refused (`409`) for an address that is listed on a blocklist, has never been
    checked, or whose observed reverse DNS does not match its name. Requires staff +
    `platform.mail_relay.manage`.

    Args:
        address (str):
        body (MailSendingIpStageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSendingIp]
    """

    kwargs = _get_kwargs(
        address=address,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    address: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailSendingIpStageUpdate,
) -> Error | MailSendingIp | None:
    """Move a sending address along the warm-up ladder (staff, audit-logged).

     One rung at a time: cold → warming → warm, any → held (a reason is required), held → cold. Promotion
    to warming or warm is refused (`409`) for an address that is listed on a blocklist, has never been
    checked, or whose observed reverse DNS does not match its name. Requires staff +
    `platform.mail_relay.manage`.

    Args:
        address (str):
        body (MailSendingIpStageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSendingIp
    """

    return (
        await asyncio_detailed(
            address=address,
            client=client,
            body=body,
        )
    ).parsed
