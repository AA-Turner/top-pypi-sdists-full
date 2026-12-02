from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_transfer_list import AdminSiteTransferList
from ...models.error import Error
from ...models.list_admin_site_transfers_status import ListAdminSiteTransfersStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListAdminSiteTransfersStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/transfers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSiteTransferList | Error | None:
    if response.status_code == 200:
        response_200 = AdminSiteTransferList.from_dict(response.json())

        return response_200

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
) -> Response[AdminSiteTransferList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminSiteTransfersStatus | Unset = UNSET,
) -> Response[AdminSiteTransferList | Error]:
    """Every site ownership transfer, across every tenant.

     The staff queue for handovers. Both organizations are named, unlike the customer view, which hides
    the counterparty — a support engineer holding one side of a disputed handover cannot resolve
    anything.

    `?status=` narrows to one lifecycle state. Newest first, capped at 200.

    Requires staff membership and `sites.transfer`.

    Args:
        status (ListAdminSiteTransfersStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteTransferList | Error]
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
    status: ListAdminSiteTransfersStatus | Unset = UNSET,
) -> AdminSiteTransferList | Error | None:
    """Every site ownership transfer, across every tenant.

     The staff queue for handovers. Both organizations are named, unlike the customer view, which hides
    the counterparty — a support engineer holding one side of a disputed handover cannot resolve
    anything.

    `?status=` narrows to one lifecycle state. Newest first, capped at 200.

    Requires staff membership and `sites.transfer`.

    Args:
        status (ListAdminSiteTransfersStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteTransferList | Error
    """

    return sync_detailed(
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminSiteTransfersStatus | Unset = UNSET,
) -> Response[AdminSiteTransferList | Error]:
    """Every site ownership transfer, across every tenant.

     The staff queue for handovers. Both organizations are named, unlike the customer view, which hides
    the counterparty — a support engineer holding one side of a disputed handover cannot resolve
    anything.

    `?status=` narrows to one lifecycle state. Newest first, capped at 200.

    Requires staff membership and `sites.transfer`.

    Args:
        status (ListAdminSiteTransfersStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteTransferList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminSiteTransfersStatus | Unset = UNSET,
) -> AdminSiteTransferList | Error | None:
    """Every site ownership transfer, across every tenant.

     The staff queue for handovers. Both organizations are named, unlike the customer view, which hides
    the counterparty — a support engineer holding one side of a disputed handover cannot resolve
    anything.

    `?status=` narrows to one lifecycle state. Newest first, capped at 200.

    Requires staff membership and `sites.transfer`.

    Args:
        status (ListAdminSiteTransfersStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteTransferList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
        )
    ).parsed
