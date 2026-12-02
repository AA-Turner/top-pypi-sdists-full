from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_admin_privacy_request_action import ActOnAdminPrivacyRequestAction
from ...models.admin_privacy_request import AdminPrivacyRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    request_id: UUID,
    action: ActOnAdminPrivacyRequestAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/privacy-requests/{request_id}/{action}".format(
            request_id=quote(str(request_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPrivacyRequest | Error | None:
    if response.status_code == 200:
        response_200 = AdminPrivacyRequest.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPrivacyRequest | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    request_id: UUID,
    action: ActOnAdminPrivacyRequestAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPrivacyRequest | Error]:
    """End a scheduled erasure's cooling-off now, or cancel it (staff).

     `expedite` is for a customer who asked support to skip the cooling-off; the erasure runs within a
    minute. Requires staff `customer.impersonate`; audit-logged. **409** unless the erasure is still
    scheduled.

    Args:
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminPrivacyRequestAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPrivacyRequest | Error]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    request_id: UUID,
    action: ActOnAdminPrivacyRequestAction,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPrivacyRequest | Error | None:
    """End a scheduled erasure's cooling-off now, or cancel it (staff).

     `expedite` is for a customer who asked support to skip the cooling-off; the erasure runs within a
    minute. Requires staff `customer.impersonate`; audit-logged. **409** unless the erasure is still
    scheduled.

    Args:
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminPrivacyRequestAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPrivacyRequest | Error
    """

    return sync_detailed(
        request_id=request_id,
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    request_id: UUID,
    action: ActOnAdminPrivacyRequestAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPrivacyRequest | Error]:
    """End a scheduled erasure's cooling-off now, or cancel it (staff).

     `expedite` is for a customer who asked support to skip the cooling-off; the erasure runs within a
    minute. Requires staff `customer.impersonate`; audit-logged. **409** unless the erasure is still
    scheduled.

    Args:
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminPrivacyRequestAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPrivacyRequest | Error]
    """

    kwargs = _get_kwargs(
        request_id=request_id,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    request_id: UUID,
    action: ActOnAdminPrivacyRequestAction,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPrivacyRequest | Error | None:
    """End a scheduled erasure's cooling-off now, or cancel it (staff).

     `expedite` is for a customer who asked support to skip the cooling-off; the erasure runs within a
    minute. Requires staff `customer.impersonate`; audit-logged. **409** unless the erasure is still
    scheduled.

    Args:
        request_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (ActOnAdminPrivacyRequestAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPrivacyRequest | Error
    """

    return (
        await asyncio_detailed(
            request_id=request_id,
            action=action,
            client=client,
        )
    ).parsed
