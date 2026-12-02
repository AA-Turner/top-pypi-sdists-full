from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_eligibility_list import AdminComputeEligibilityList
from ...models.error import Error
from ...models.list_admin_compute_eligibility_state import ListAdminComputeEligibilityState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminComputeEligibilityState | Unset = UNSET,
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
        "url": "/v1/admin/compute/eligibility",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeEligibilityList | Error | None:
    if response.status_code == 200:
        response_200 = AdminComputeEligibilityList.from_dict(response.json())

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
) -> Response[AdminComputeEligibilityList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminComputeEligibilityState | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminComputeEligibilityList | Error]:
    """The own-cloud verification queue.

     Every organisation that has applied to run machines on our own infrastructure. `?state=` narrows and
    defaults to **pending**, because that is the queue; `all` is the full history. Requires the staff
    key `customer.view`.

    Args:
        state (ListAdminComputeEligibilityState | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityList | Error]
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
    state: ListAdminComputeEligibilityState | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminComputeEligibilityList | Error | None:
    """The own-cloud verification queue.

     Every organisation that has applied to run machines on our own infrastructure. `?state=` narrows and
    defaults to **pending**, because that is the queue; `all` is the full history. Requires the staff
    key `customer.view`.

    Args:
        state (ListAdminComputeEligibilityState | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityList | Error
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
    state: ListAdminComputeEligibilityState | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminComputeEligibilityList | Error]:
    """The own-cloud verification queue.

     Every organisation that has applied to run machines on our own infrastructure. `?state=` narrows and
    defaults to **pending**, because that is the queue; `all` is the full history. Requires the staff
    key `customer.view`.

    Args:
        state (ListAdminComputeEligibilityState | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityList | Error]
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
    state: ListAdminComputeEligibilityState | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminComputeEligibilityList | Error | None:
    """The own-cloud verification queue.

     Every organisation that has applied to run machines on our own infrastructure. `?state=` narrows and
    defaults to **pending**, because that is the queue; `all` is the full history. Requires the staff
    key `customer.view`.

    Args:
        state (ListAdminComputeEligibilityState | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
