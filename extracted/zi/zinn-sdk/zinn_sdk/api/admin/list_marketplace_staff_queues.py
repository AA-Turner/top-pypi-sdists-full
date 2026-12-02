from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_marketplace_staff_queues_response_200 import ListMarketplaceStaffQueuesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/staff-queues",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListMarketplaceStaffQueuesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListMarketplaceStaffQueuesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListMarketplaceStaffQueuesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListMarketplaceStaffQueuesResponse200]:
    """How many marketplace items wait on staff, per queue (admin nav badges).

     SELLERAPPROVE1112 (owner 2026-11-12). One row per queue that needs a person: seller identity checks
    (`submitted`/`in_review`), payout methods (`pending_review`) and listings (`in_review`). `nav_id` is
    the admin nav entry the count belongs on. Counts only. The same queues raise one ops alert each
    (Telegram + e-mail) and appear in the daily summary.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceStaffQueuesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListMarketplaceStaffQueuesResponse200 | None:
    """How many marketplace items wait on staff, per queue (admin nav badges).

     SELLERAPPROVE1112 (owner 2026-11-12). One row per queue that needs a person: seller identity checks
    (`submitted`/`in_review`), payout methods (`pending_review`) and listings (`in_review`). `nav_id` is
    the admin nav entry the count belongs on. Counts only. The same queues raise one ops alert each
    (Telegram + e-mail) and appear in the daily summary.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceStaffQueuesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListMarketplaceStaffQueuesResponse200]:
    """How many marketplace items wait on staff, per queue (admin nav badges).

     SELLERAPPROVE1112 (owner 2026-11-12). One row per queue that needs a person: seller identity checks
    (`submitted`/`in_review`), payout methods (`pending_review`) and listings (`in_review`). `nav_id` is
    the admin nav entry the count belongs on. Counts only. The same queues raise one ops alert each
    (Telegram + e-mail) and appear in the daily summary.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListMarketplaceStaffQueuesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListMarketplaceStaffQueuesResponse200 | None:
    """How many marketplace items wait on staff, per queue (admin nav badges).

     SELLERAPPROVE1112 (owner 2026-11-12). One row per queue that needs a person: seller identity checks
    (`submitted`/`in_review`), payout methods (`pending_review`) and listings (`in_review`). `nav_id` is
    the admin nav entry the count belongs on. Counts only. The same queues raise one ops alert each
    (Telegram + e-mail) and appear in the daily summary.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListMarketplaceStaffQueuesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
