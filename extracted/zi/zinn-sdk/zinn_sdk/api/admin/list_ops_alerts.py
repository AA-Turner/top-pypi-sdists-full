from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ops_alerts_response_200 import ListOpsAlertsResponse200
from ...models.list_ops_alerts_state import ListOpsAlertsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListOpsAlertsState | Unset = ListOpsAlertsState.OPEN,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ops-alerts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListOpsAlertsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListOpsAlertsResponse200.from_dict(response.json())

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
) -> Response[Error | ListOpsAlertsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListOpsAlertsState | Unset = ListOpsAlertsState.OPEN,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListOpsAlertsResponse200]:
    """The operator alert inbox (staff).

     Every condition our monitors watch that is (or was) unhealthy - what GitHub Actions used to file as
    issues, and every scheduled job moved off GitHub (s1014 L02, owner 2026-10-14 "Our own system").
    Open alerts by default; `state=resolved` or `state=all` for the rest. Requires staff +
    `ops.deploys.read`. Each opened, reopened, escalated and resolved transition is also sent to the
    operator on e-mail and Telegram.

    Args:
        state (ListOpsAlertsState | Unset):  Default: ListOpsAlertsState.OPEN.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOpsAlertsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListOpsAlertsState | Unset = ListOpsAlertsState.OPEN,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListOpsAlertsResponse200 | None:
    """The operator alert inbox (staff).

     Every condition our monitors watch that is (or was) unhealthy - what GitHub Actions used to file as
    issues, and every scheduled job moved off GitHub (s1014 L02, owner 2026-10-14 "Our own system").
    Open alerts by default; `state=resolved` or `state=all` for the rest. Requires staff +
    `ops.deploys.read`. Each opened, reopened, escalated and resolved transition is also sent to the
    operator on e-mail and Telegram.

    Args:
        state (ListOpsAlertsState | Unset):  Default: ListOpsAlertsState.OPEN.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOpsAlertsResponse200
    """

    return sync_detailed(
        client=client,
        state=state,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListOpsAlertsState | Unset = ListOpsAlertsState.OPEN,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListOpsAlertsResponse200]:
    """The operator alert inbox (staff).

     Every condition our monitors watch that is (or was) unhealthy - what GitHub Actions used to file as
    issues, and every scheduled job moved off GitHub (s1014 L02, owner 2026-10-14 "Our own system").
    Open alerts by default; `state=resolved` or `state=all` for the rest. Requires staff +
    `ops.deploys.read`. Each opened, reopened, escalated and resolved transition is also sent to the
    operator on e-mail and Telegram.

    Args:
        state (ListOpsAlertsState | Unset):  Default: ListOpsAlertsState.OPEN.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOpsAlertsResponse200]
    """

    kwargs = _get_kwargs(
        state=state,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListOpsAlertsState | Unset = ListOpsAlertsState.OPEN,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListOpsAlertsResponse200 | None:
    """The operator alert inbox (staff).

     Every condition our monitors watch that is (or was) unhealthy - what GitHub Actions used to file as
    issues, and every scheduled job moved off GitHub (s1014 L02, owner 2026-10-14 "Our own system").
    Open alerts by default; `state=resolved` or `state=all` for the rest. Requires staff +
    `ops.deploys.read`. Each opened, reopened, escalated and resolved transition is also sent to the
    operator on e-mail and Telegram.

    Args:
        state (ListOpsAlertsState | Unset):  Default: ListOpsAlertsState.OPEN.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOpsAlertsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
