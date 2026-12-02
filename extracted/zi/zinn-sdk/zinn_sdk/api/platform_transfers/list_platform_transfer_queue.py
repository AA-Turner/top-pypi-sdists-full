from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_platform_transfer_list import StaffPlatformTransferList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: list[str] | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: list[str] | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform-transfers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffPlatformTransferList | None:
    if response.status_code == 200:
        response_200 = StaffPlatformTransferList.from_dict(response.json())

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
) -> Response[Error | StaffPlatformTransferList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: list[str] | Unset = UNSET,
) -> Response[Error | StaffPlatformTransferList]:
    """The platform-transfer fulfilment queue (staff).

     Every transfer a specialist still owes a customer, ordered by SLA due date with undated rows last.
    Cross-tenant, so each row carries `org_name`. Requires `extras.fulfil` — one queue, the same two
    departments that already work extras.

    `payment_failed` is included in the default set on purpose: a customer whose card was declined is a
    sale one phone call from being made, and a queue that hides them is how an order quietly evaporates.
    `total` is the true count beside a capped page.

    Args:
        status (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffPlatformTransferList]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: list[str] | Unset = UNSET,
) -> Error | StaffPlatformTransferList | None:
    """The platform-transfer fulfilment queue (staff).

     Every transfer a specialist still owes a customer, ordered by SLA due date with undated rows last.
    Cross-tenant, so each row carries `org_name`. Requires `extras.fulfil` — one queue, the same two
    departments that already work extras.

    `payment_failed` is included in the default set on purpose: a customer whose card was declined is a
    sale one phone call from being made, and a queue that hides them is how an order quietly evaporates.
    `total` is the true count beside a capped page.

    Args:
        status (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffPlatformTransferList
    """

    return sync_detailed(
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: list[str] | Unset = UNSET,
) -> Response[Error | StaffPlatformTransferList]:
    """The platform-transfer fulfilment queue (staff).

     Every transfer a specialist still owes a customer, ordered by SLA due date with undated rows last.
    Cross-tenant, so each row carries `org_name`. Requires `extras.fulfil` — one queue, the same two
    departments that already work extras.

    `payment_failed` is included in the default set on purpose: a customer whose card was declined is a
    sale one phone call from being made, and a queue that hides them is how an order quietly evaporates.
    `total` is the true count beside a capped page.

    Args:
        status (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffPlatformTransferList]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: list[str] | Unset = UNSET,
) -> Error | StaffPlatformTransferList | None:
    """The platform-transfer fulfilment queue (staff).

     Every transfer a specialist still owes a customer, ordered by SLA due date with undated rows last.
    Cross-tenant, so each row carries `org_name`. Requires `extras.fulfil` — one queue, the same two
    departments that already work extras.

    `payment_failed` is included in the default set on purpose: a customer whose card was declined is a
    sale one phone call from being made, and a queue that hides them is how an order quietly evaporates.
    `total` is the true count beside a capped page.

    Args:
        status (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffPlatformTransferList
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
        )
    ).parsed
