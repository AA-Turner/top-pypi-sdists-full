from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.provisioning_task_page import ProvisioningTaskPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/provisioning",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProvisioningTaskPage | None:
    if response.status_code == 200:
        response_200 = ProvisioningTaskPage.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProvisioningTaskPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ProvisioningTaskPage]:
    """The recent provisioning feed (staff).

     Recent provisioning/teardown activity across the fleet, read from **Temporal Visibility** and joined
    to the site and account each run is building. Each row carries the run's status, how long it has
    taken, the worker it landed on and — for a failure — why, taken from the workflow's closing event
    or, for a run the provisioning reaper timed out, from the reason it recorded.

    `step`/`steps_done`/`steps_total` are the running workflow's **own** answer to a progress query,
    asked only of running runs and capped per page. When a run does not answer (a worker on older code,
    or none at all) `steps_total` is `0` and `step` is blank, which the console renders as "progress
    unavailable" — never as an empty progress bar, which would claim the run had done nothing.

    Cursor pagination passes Temporal's own opaque page token through base64. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProvisioningTaskPage]
    """

    kwargs = _get_kwargs(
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ProvisioningTaskPage | None:
    """The recent provisioning feed (staff).

     Recent provisioning/teardown activity across the fleet, read from **Temporal Visibility** and joined
    to the site and account each run is building. Each row carries the run's status, how long it has
    taken, the worker it landed on and — for a failure — why, taken from the workflow's closing event
    or, for a run the provisioning reaper timed out, from the reason it recorded.

    `step`/`steps_done`/`steps_total` are the running workflow's **own** answer to a progress query,
    asked only of running runs and capped per page. When a run does not answer (a worker on older code,
    or none at all) `steps_total` is `0` and `step` is blank, which the console renders as "progress
    unavailable" — never as an empty progress bar, which would claim the run had done nothing.

    Cursor pagination passes Temporal's own opaque page token through base64. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProvisioningTaskPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ProvisioningTaskPage]:
    """The recent provisioning feed (staff).

     Recent provisioning/teardown activity across the fleet, read from **Temporal Visibility** and joined
    to the site and account each run is building. Each row carries the run's status, how long it has
    taken, the worker it landed on and — for a failure — why, taken from the workflow's closing event
    or, for a run the provisioning reaper timed out, from the reason it recorded.

    `step`/`steps_done`/`steps_total` are the running workflow's **own** answer to a progress query,
    asked only of running runs and capped per page. When a run does not answer (a worker on older code,
    or none at all) `steps_total` is `0` and `step` is blank, which the console renders as "progress
    unavailable" — never as an empty progress bar, which would claim the run had done nothing.

    Cursor pagination passes Temporal's own opaque page token through base64. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProvisioningTaskPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ProvisioningTaskPage | None:
    """The recent provisioning feed (staff).

     Recent provisioning/teardown activity across the fleet, read from **Temporal Visibility** and joined
    to the site and account each run is building. Each row carries the run's status, how long it has
    taken, the worker it landed on and — for a failure — why, taken from the workflow's closing event
    or, for a run the provisioning reaper timed out, from the reason it recorded.

    `step`/`steps_done`/`steps_total` are the running workflow's **own** answer to a progress query,
    asked only of running runs and capped per page. When a run does not answer (a worker on older code,
    or none at all) `steps_total` is `0` and `step` is blank, which the console renders as "progress
    unavailable" — never as an empty progress bar, which would claim the run had done nothing.

    Cursor pagination passes Temporal's own opaque page token through base64. Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProvisioningTaskPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
