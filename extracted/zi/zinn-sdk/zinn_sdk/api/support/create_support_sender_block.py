from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.support_sender_block import SupportSenderBlock
from ...models.support_sender_block_create import SupportSenderBlockCreate
from ...types import Response


def _get_kwargs(
    *,
    body: SupportSenderBlockCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/support/sender-blocks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportSenderBlock | None:
    if response.status_code == 201:
        response_201 = SupportSenderBlock.from_dict(response.json())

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
) -> Response[Error | SupportSenderBlock]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SupportSenderBlockCreate,
) -> Response[Error | SupportSenderBlock]:
    """Block a sender (an e-mail address, a domain or an IP) from reaching support.

     Inbound mail from a blocked address or domain is held (logged, not filed); a public form submission
    (plugin desk, website chat ticket) from a blocked address or IP is answered like the honeypot and
    logged. `reason` is required; `duration_hours` null = permanent, otherwise one of the restriction
    durations. Audit-logged. Staff only, `tickets.manage`. `422` codes: `sender_block_invalid`,
    `sender_block_duration`.

    Args:
        body (SupportSenderBlockCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportSenderBlock]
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
    body: SupportSenderBlockCreate,
) -> Error | SupportSenderBlock | None:
    """Block a sender (an e-mail address, a domain or an IP) from reaching support.

     Inbound mail from a blocked address or domain is held (logged, not filed); a public form submission
    (plugin desk, website chat ticket) from a blocked address or IP is answered like the honeypot and
    logged. `reason` is required; `duration_hours` null = permanent, otherwise one of the restriction
    durations. Audit-logged. Staff only, `tickets.manage`. `422` codes: `sender_block_invalid`,
    `sender_block_duration`.

    Args:
        body (SupportSenderBlockCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportSenderBlock
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SupportSenderBlockCreate,
) -> Response[Error | SupportSenderBlock]:
    """Block a sender (an e-mail address, a domain or an IP) from reaching support.

     Inbound mail from a blocked address or domain is held (logged, not filed); a public form submission
    (plugin desk, website chat ticket) from a blocked address or IP is answered like the honeypot and
    logged. `reason` is required; `duration_hours` null = permanent, otherwise one of the restriction
    durations. Audit-logged. Staff only, `tickets.manage`. `422` codes: `sender_block_invalid`,
    `sender_block_duration`.

    Args:
        body (SupportSenderBlockCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportSenderBlock]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SupportSenderBlockCreate,
) -> Error | SupportSenderBlock | None:
    """Block a sender (an e-mail address, a domain or an IP) from reaching support.

     Inbound mail from a blocked address or domain is held (logged, not filed); a public form submission
    (plugin desk, website chat ticket) from a blocked address or IP is answered like the honeypot and
    logged. `reason` is required; `duration_hours` null = permanent, otherwise one of the restriction
    durations. Audit-logged. Staff only, `tickets.manage`. `422` codes: `sender_block_invalid`,
    `sender_block_duration`.

    Args:
        body (SupportSenderBlockCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportSenderBlock
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
