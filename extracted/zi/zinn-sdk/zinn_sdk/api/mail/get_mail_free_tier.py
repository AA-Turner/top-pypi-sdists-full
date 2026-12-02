from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_free_tier import MailFreeTier
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/free-tier",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailFreeTier | None:
    if response.status_code == 200:
        response_200 = MailFreeTier.from_dict(response.json())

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
) -> Response[Error | MailFreeTier]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailFreeTier]:
    """What a free mailbox is, and what it costs to provide.

     The free mailbox tier's quota, per-organization ceiling and derived capacity. Requires `mail.view`.

    ⭐ **Published rather than written down.** Every figure is computed from the measured relay capacity
    and the configured quota, so raising the quota lowers the mailbox count and raises the stated per-
    mailbox cost with no second edit. A screen or a pricing page that restated these numbers would be a
    second expression of the same arithmetic, and would go stale the first time the quota moved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailFreeTier]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailFreeTier | None:
    """What a free mailbox is, and what it costs to provide.

     The free mailbox tier's quota, per-organization ceiling and derived capacity. Requires `mail.view`.

    ⭐ **Published rather than written down.** Every figure is computed from the measured relay capacity
    and the configured quota, so raising the quota lowers the mailbox count and raises the stated per-
    mailbox cost with no second edit. A screen or a pricing page that restated these numbers would be a
    second expression of the same arithmetic, and would go stale the first time the quota moved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailFreeTier
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailFreeTier]:
    """What a free mailbox is, and what it costs to provide.

     The free mailbox tier's quota, per-organization ceiling and derived capacity. Requires `mail.view`.

    ⭐ **Published rather than written down.** Every figure is computed from the measured relay capacity
    and the configured quota, so raising the quota lowers the mailbox count and raises the stated per-
    mailbox cost with no second edit. A screen or a pricing page that restated these numbers would be a
    second expression of the same arithmetic, and would go stale the first time the quota moved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailFreeTier]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailFreeTier | None:
    """What a free mailbox is, and what it costs to provide.

     The free mailbox tier's quota, per-organization ceiling and derived capacity. Requires `mail.view`.

    ⭐ **Published rather than written down.** Every figure is computed from the measured relay capacity
    and the configured quota, so raising the quota lowers the mailbox count and raises the stated per-
    mailbox cost with no second edit. A screen or a pricing page that restated these numbers would be a
    second expression of the same arithmetic, and would go stale the first time the quota moved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailFreeTier
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
