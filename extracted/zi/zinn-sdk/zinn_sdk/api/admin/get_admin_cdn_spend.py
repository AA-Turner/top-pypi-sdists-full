from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cdn_spend_envelope import AdminCdnSpendEnvelope
from ...models.error import Error
from ...models.get_admin_cdn_spend_status import GetAdminCdnSpendStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: GetAdminCdnSpendStatus | Unset = UNSET,
    limit: int | Unset = 200,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/cdn-spend",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCdnSpendEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminCdnSpendEnvelope.from_dict(response.json())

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
) -> Response[AdminCdnSpendEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: GetAdminCdnSpendStatus | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[AdminCdnSpendEnvelope | Error]:
    """The CDN cost cap - policy, vendor switches and budgets, site meters, events (staff).

     docs/1302 §5 (CDNOVERAGE). The one `edge_cdn_spend_policy` row, each pool vendor's enforce switch
    and account budget, the top-up tiers, metered sites (paused first, then by spend; `total_sites`
    counts every row the filter matches, `paused_sites` every paused one) and the latest 100 events.
    Amounts are integer USD micros. Requires `billing.view`.

    Args:
        status (GetAdminCdnSpendStatus | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendEnvelope | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: GetAdminCdnSpendStatus | Unset = UNSET,
    limit: int | Unset = 200,
) -> AdminCdnSpendEnvelope | Error | None:
    """The CDN cost cap - policy, vendor switches and budgets, site meters, events (staff).

     docs/1302 §5 (CDNOVERAGE). The one `edge_cdn_spend_policy` row, each pool vendor's enforce switch
    and account budget, the top-up tiers, metered sites (paused first, then by spend; `total_sites`
    counts every row the filter matches, `paused_sites` every paused one) and the latest 100 events.
    Amounts are integer USD micros. Requires `billing.view`.

    Args:
        status (GetAdminCdnSpendStatus | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendEnvelope | Error
    """

    return sync_detailed(
        client=client,
        status=status,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: GetAdminCdnSpendStatus | Unset = UNSET,
    limit: int | Unset = 200,
) -> Response[AdminCdnSpendEnvelope | Error]:
    """The CDN cost cap - policy, vendor switches and budgets, site meters, events (staff).

     docs/1302 §5 (CDNOVERAGE). The one `edge_cdn_spend_policy` row, each pool vendor's enforce switch
    and account budget, the top-up tiers, metered sites (paused first, then by spend; `total_sites`
    counts every row the filter matches, `paused_sites` every paused one) and the latest 100 events.
    Amounts are integer USD micros. Requires `billing.view`.

    Args:
        status (GetAdminCdnSpendStatus | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCdnSpendEnvelope | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: GetAdminCdnSpendStatus | Unset = UNSET,
    limit: int | Unset = 200,
) -> AdminCdnSpendEnvelope | Error | None:
    """The CDN cost cap - policy, vendor switches and budgets, site meters, events (staff).

     docs/1302 §5 (CDNOVERAGE). The one `edge_cdn_spend_policy` row, each pool vendor's enforce switch
    and account budget, the top-up tiers, metered sites (paused first, then by spend; `total_sites`
    counts every row the filter matches, `paused_sites` every paused one) and the latest 100 events.
    Amounts are integer USD micros. Requires `billing.view`.

    Args:
        status (GetAdminCdnSpendStatus | Unset):
        limit (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCdnSpendEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            limit=limit,
        )
    ).parsed
