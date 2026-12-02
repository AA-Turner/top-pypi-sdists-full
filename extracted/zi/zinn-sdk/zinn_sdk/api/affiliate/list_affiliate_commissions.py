from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_affiliate_commissions_response_200 import ListAffiliateCommissionsResponse200
from ...models.list_affiliate_commissions_state import ListAffiliateCommissionsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    state: ListAffiliateCommissionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/affiliate/commissions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAffiliateCommissionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAffiliateCommissionsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAffiliateCommissionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListAffiliateCommissionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | ListAffiliateCommissionsResponse200]:
    """Your earnings ledger.

     Gated on `affiliate.view`. One row per payment a referred customer made. `basis` is the payment the
    commission was computed from and `rate_bps` the rate applied, so every line can show its own working
    years later without reconstructing anything.

    Args:
        org_id (UUID | Unset):
        state (ListAffiliateCommissionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAffiliateCommissionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        state=state,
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
    org_id: UUID | Unset = UNSET,
    state: ListAffiliateCommissionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | ListAffiliateCommissionsResponse200 | None:
    """Your earnings ledger.

     Gated on `affiliate.view`. One row per payment a referred customer made. `basis` is the payment the
    commission was computed from and `rate_bps` the rate applied, so every line can show its own working
    years later without reconstructing anything.

    Args:
        org_id (UUID | Unset):
        state (ListAffiliateCommissionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAffiliateCommissionsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        state=state,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListAffiliateCommissionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | ListAffiliateCommissionsResponse200]:
    """Your earnings ledger.

     Gated on `affiliate.view`. One row per payment a referred customer made. `basis` is the payment the
    commission was computed from and `rate_bps` the rate applied, so every line can show its own working
    years later without reconstructing anything.

    Args:
        org_id (UUID | Unset):
        state (ListAffiliateCommissionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAffiliateCommissionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        state=state,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    state: ListAffiliateCommissionsState | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | ListAffiliateCommissionsResponse200 | None:
    """Your earnings ledger.

     Gated on `affiliate.view`. One row per payment a referred customer made. `basis` is the payment the
    commission was computed from and `rate_bps` the rate applied, so every line can show its own working
    years later without reconstructing anything.

    Args:
        org_id (UUID | Unset):
        state (ListAffiliateCommissionsState | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAffiliateCommissionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            state=state,
            limit=limit,
            offset=offset,
        )
    ).parsed
