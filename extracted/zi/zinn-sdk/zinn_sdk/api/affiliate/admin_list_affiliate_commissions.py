from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_affiliate_commissions_response_200 import AdminListAffiliateCommissionsResponse200
from ...models.admin_list_affiliate_commissions_state import AdminListAffiliateCommissionsState
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: AdminListAffiliateCommissionsState | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/affiliate/commissions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListAffiliateCommissionsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListAffiliateCommissionsResponse200.from_dict(response.json())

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
) -> Response[AdminListAffiliateCommissionsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListAffiliateCommissionsState | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminListAffiliateCommissionsResponse200 | Error]:
    """The commission ledger across every affiliate (staff).

     Gated on `affiliate.admin`, staff org only.

    Args:
        state (AdminListAffiliateCommissionsState | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListAffiliateCommissionsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        org_id=org_id,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListAffiliateCommissionsState | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminListAffiliateCommissionsResponse200 | Error | None:
    """The commission ledger across every affiliate (staff).

     Gated on `affiliate.admin`, staff org only.

    Args:
        state (AdminListAffiliateCommissionsState | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListAffiliateCommissionsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        org_id=org_id,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListAffiliateCommissionsState | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[AdminListAffiliateCommissionsResponse200 | Error]:
    """The commission ledger across every affiliate (staff).

     Gated on `affiliate.admin`, staff org only.

    Args:
        state (AdminListAffiliateCommissionsState | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListAffiliateCommissionsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        org_id=org_id,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListAffiliateCommissionsState | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> AdminListAffiliateCommissionsResponse200 | Error | None:
    """The commission ledger across every affiliate (staff).

     Gated on `affiliate.admin`, staff org only.

    Args:
        state (AdminListAffiliateCommissionsState | Unset):
        org_id (UUID | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListAffiliateCommissionsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            org_id=org_id,
            limit=limit,
            offset=offset,
        )
    ).parsed
