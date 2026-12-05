from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.uptime_monitor_create import UptimeMonitorCreate
from ...models.uptime_monitor_detail import UptimeMonitorDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UptimeMonitorCreate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/monitors",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UptimeMonitorDetail | None:
    if response.status_code == 201:
        response_201 = UptimeMonitorDetail.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UptimeMonitorDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorDetail]:
    """Start watching a web address.

     Gated on `uptime.manage`. The address may be **any public http(s) URL** — we do not need to host it,
    and it need not belong to the customer at all. Refused with 422 when the address is not a public web
    address (an internal or non-HTTP address is refused in wording that does not confirm our network
    shape), when this organisation already watches it, or when its allowance is used up. Every account
    includes ten monitored URLs; further capacity is the `uptime_urls_10`, `uptime_urls_50` or
    `uptime_urls_200` extra. A caller in more than one organisation who selects none (`X-Zinn-Org` or
    `?org_id=`) gets `422` and nothing is created.

    Args:
        org_id (UUID | Unset):
        body (UptimeMonitorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorDetail | None:
    """Start watching a web address.

     Gated on `uptime.manage`. The address may be **any public http(s) URL** — we do not need to host it,
    and it need not belong to the customer at all. Refused with 422 when the address is not a public web
    address (an internal or non-HTTP address is refused in wording that does not confirm our network
    shape), when this organisation already watches it, or when its allowance is used up. Every account
    includes ten monitored URLs; further capacity is the `uptime_urls_10`, `uptime_urls_50` or
    `uptime_urls_200` extra. A caller in more than one organisation who selects none (`X-Zinn-Org` or
    `?org_id=`) gets `422` and nothing is created.

    Args:
        org_id (UUID | Unset):
        body (UptimeMonitorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorDetail
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | UptimeMonitorDetail]:
    """Start watching a web address.

     Gated on `uptime.manage`. The address may be **any public http(s) URL** — we do not need to host it,
    and it need not belong to the customer at all. Refused with 422 when the address is not a public web
    address (an internal or non-HTTP address is refused in wording that does not confirm our network
    shape), when this organisation already watches it, or when its allowance is used up. Every account
    includes ten monitored URLs; further capacity is the `uptime_urls_10`, `uptime_urls_50` or
    `uptime_urls_200` extra. A caller in more than one organisation who selects none (`X-Zinn-Org` or
    `?org_id=`) gets `422` and nothing is created.

    Args:
        org_id (UUID | Unset):
        body (UptimeMonitorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UptimeMonitorDetail]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UptimeMonitorCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | UptimeMonitorDetail | None:
    """Start watching a web address.

     Gated on `uptime.manage`. The address may be **any public http(s) URL** — we do not need to host it,
    and it need not belong to the customer at all. Refused with 422 when the address is not a public web
    address (an internal or non-HTTP address is refused in wording that does not confirm our network
    shape), when this organisation already watches it, or when its allowance is used up. Every account
    includes ten monitored URLs; further capacity is the `uptime_urls_10`, `uptime_urls_50` or
    `uptime_urls_200` extra. A caller in more than one organisation who selects none (`X-Zinn-Org` or
    `?org_id=`) gets `422` and nothing is created.

    Args:
        org_id (UUID | Unset):
        body (UptimeMonitorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UptimeMonitorDetail
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
