from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_privacy_request_list import AdminPrivacyRequestList
from ...models.error import Error
from ...models.list_admin_privacy_requests_kind import ListAdminPrivacyRequestsKind
from ...models.privacy_request_status import PrivacyRequestStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    kind: ListAdminPrivacyRequestsKind | Unset = UNSET,
    status: PrivacyRequestStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/privacy-requests",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPrivacyRequestList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPrivacyRequestList.from_dict(response.json())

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
) -> Response[AdminPrivacyRequestList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListAdminPrivacyRequestsKind | Unset = UNSET,
    status: PrivacyRequestStatus | Unset = UNSET,
) -> Response[AdminPrivacyRequestList | Error]:
    """Every organization's GDPR requests (staff).

     Newest 200, filterable by `kind` and `status`. Requires staff `customer.view`.

    Args:
        kind (ListAdminPrivacyRequestsKind | Unset):
        status (PrivacyRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPrivacyRequestList | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    kind: ListAdminPrivacyRequestsKind | Unset = UNSET,
    status: PrivacyRequestStatus | Unset = UNSET,
) -> AdminPrivacyRequestList | Error | None:
    """Every organization's GDPR requests (staff).

     Newest 200, filterable by `kind` and `status`. Requires staff `customer.view`.

    Args:
        kind (ListAdminPrivacyRequestsKind | Unset):
        status (PrivacyRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPrivacyRequestList | Error
    """

    return sync_detailed(
        client=client,
        kind=kind,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    kind: ListAdminPrivacyRequestsKind | Unset = UNSET,
    status: PrivacyRequestStatus | Unset = UNSET,
) -> Response[AdminPrivacyRequestList | Error]:
    """Every organization's GDPR requests (staff).

     Newest 200, filterable by `kind` and `status`. Requires staff `customer.view`.

    Args:
        kind (ListAdminPrivacyRequestsKind | Unset):
        status (PrivacyRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPrivacyRequestList | Error]
    """

    kwargs = _get_kwargs(
        kind=kind,
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    kind: ListAdminPrivacyRequestsKind | Unset = UNSET,
    status: PrivacyRequestStatus | Unset = UNSET,
) -> AdminPrivacyRequestList | Error | None:
    """Every organization's GDPR requests (staff).

     Newest 200, filterable by `kind` and `status`. Requires staff `customer.view`.

    Args:
        kind (ListAdminPrivacyRequestsKind | Unset):
        status (PrivacyRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPrivacyRequestList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            kind=kind,
            status=status,
        )
    ).parsed
