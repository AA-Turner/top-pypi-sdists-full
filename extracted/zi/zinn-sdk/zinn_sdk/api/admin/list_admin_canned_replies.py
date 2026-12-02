from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_canned_reply_list import AdminCannedReplyList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/canned-replies",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCannedReplyList | Error | None:
    if response.status_code == 200:
        response_200 = AdminCannedReplyList.from_dict(response.json())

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
) -> Response[AdminCannedReplyList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCannedReplyList | Error]:
    """List the staff canned-reply library (tickets and live chat).

     One library for ticket replies and our own live chat (s1014 L39): platform-org canned replies,
    written in English. A reply inserted into a ticket is translated into the customer's language when
    it is sent, like any staff reply. Placeholders `{name}`, `{site}` and `{plan}` are filled by the
    console. Staff only plus `tickets.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCannedReplyList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCannedReplyList | Error | None:
    """List the staff canned-reply library (tickets and live chat).

     One library for ticket replies and our own live chat (s1014 L39): platform-org canned replies,
    written in English. A reply inserted into a ticket is translated into the customer's language when
    it is sent, like any staff reply. Placeholders `{name}`, `{site}` and `{plan}` are filled by the
    console. Staff only plus `tickets.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCannedReplyList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCannedReplyList | Error]:
    """List the staff canned-reply library (tickets and live chat).

     One library for ticket replies and our own live chat (s1014 L39): platform-org canned replies,
    written in English. A reply inserted into a ticket is translated into the customer's language when
    it is sent, like any staff reply. Placeholders `{name}`, `{site}` and `{plan}` are filled by the
    console. Staff only plus `tickets.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCannedReplyList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCannedReplyList | Error | None:
    """List the staff canned-reply library (tickets and live chat).

     One library for ticket replies and our own live chat (s1014 L39): platform-org canned replies,
    written in English. A reply inserted into a ticket is translated into the customer's language when
    it is sent, like any staff reply. Placeholders `{name}`, `{site}` and `{plan}` are filled by the
    console. Staff only plus `tickets.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCannedReplyList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
