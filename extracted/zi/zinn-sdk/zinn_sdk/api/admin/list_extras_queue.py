from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_extras_queue_overdue import ListExtrasQueueOverdue
from ...models.list_extras_queue_response_200 import ListExtrasQueueResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: str | Unset = UNSET,
    overdue: ListExtrasQueueOverdue | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["status"] = status

    json_overdue: str | Unset = UNSET
    if not isinstance(overdue, Unset):
        json_overdue = overdue.value

    params["overdue"] = json_overdue

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/extras/queue",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListExtrasQueueResponse200 | None:
    if response.status_code == 200:
        response_200 = ListExtrasQueueResponse200.from_dict(response.json())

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
) -> Response[Error | ListExtrasQueueResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    overdue: ListExtrasQueueOverdue | Unset = UNSET,
) -> Response[Error | ListExtrasQueueResponse200]:
    """Services a customer has paid for that a person still has to deliver (staff).

     The extras fulfilment queue, **soonest deadline first**. Requires staff + `extras.fulfil`.

    Until this endpoint existed an `awaiting_staff` purchase was unreachable by anyone:
    `complete_purchase` had one caller and it was the automated fulfilment path, so a Managed Migration
    or a Malware Cleanup was charged and then parked for ever.

    Deliberately **not** cursor-paginated. Cursor pagination keys on `-id` and replaces any other
    ordering, which would silently discard the due-date order that the 3-5 working-day delivery promise
    depends on — a queue sorted newest-first delivers the urgent job last. The window is capped and
    `total` always carries the true count, so a long backlog says so rather than looking finished.

    Args:
        status (str | Unset):
        overdue (ListExtrasQueueOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExtrasQueueResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        overdue=overdue,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    overdue: ListExtrasQueueOverdue | Unset = UNSET,
) -> Error | ListExtrasQueueResponse200 | None:
    """Services a customer has paid for that a person still has to deliver (staff).

     The extras fulfilment queue, **soonest deadline first**. Requires staff + `extras.fulfil`.

    Until this endpoint existed an `awaiting_staff` purchase was unreachable by anyone:
    `complete_purchase` had one caller and it was the automated fulfilment path, so a Managed Migration
    or a Malware Cleanup was charged and then parked for ever.

    Deliberately **not** cursor-paginated. Cursor pagination keys on `-id` and replaces any other
    ordering, which would silently discard the due-date order that the 3-5 working-day delivery promise
    depends on — a queue sorted newest-first delivers the urgent job last. The window is capped and
    `total` always carries the true count, so a long backlog says so rather than looking finished.

    Args:
        status (str | Unset):
        overdue (ListExtrasQueueOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExtrasQueueResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
        overdue=overdue,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    overdue: ListExtrasQueueOverdue | Unset = UNSET,
) -> Response[Error | ListExtrasQueueResponse200]:
    """Services a customer has paid for that a person still has to deliver (staff).

     The extras fulfilment queue, **soonest deadline first**. Requires staff + `extras.fulfil`.

    Until this endpoint existed an `awaiting_staff` purchase was unreachable by anyone:
    `complete_purchase` had one caller and it was the automated fulfilment path, so a Managed Migration
    or a Malware Cleanup was charged and then parked for ever.

    Deliberately **not** cursor-paginated. Cursor pagination keys on `-id` and replaces any other
    ordering, which would silently discard the due-date order that the 3-5 working-day delivery promise
    depends on — a queue sorted newest-first delivers the urgent job last. The window is capped and
    `total` always carries the true count, so a long backlog says so rather than looking finished.

    Args:
        status (str | Unset):
        overdue (ListExtrasQueueOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExtrasQueueResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        overdue=overdue,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    overdue: ListExtrasQueueOverdue | Unset = UNSET,
) -> Error | ListExtrasQueueResponse200 | None:
    """Services a customer has paid for that a person still has to deliver (staff).

     The extras fulfilment queue, **soonest deadline first**. Requires staff + `extras.fulfil`.

    Until this endpoint existed an `awaiting_staff` purchase was unreachable by anyone:
    `complete_purchase` had one caller and it was the automated fulfilment path, so a Managed Migration
    or a Malware Cleanup was charged and then parked for ever.

    Deliberately **not** cursor-paginated. Cursor pagination keys on `-id` and replaces any other
    ordering, which would silently discard the due-date order that the 3-5 working-day delivery promise
    depends on — a queue sorted newest-first delivers the urgent job last. The window is capped and
    `total` always carries the true count, so a long backlog says so rather than looking finished.

    Args:
        status (str | Unset):
        overdue (ListExtrasQueueOverdue | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExtrasQueueResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            overdue=overdue,
        )
    ).parsed
