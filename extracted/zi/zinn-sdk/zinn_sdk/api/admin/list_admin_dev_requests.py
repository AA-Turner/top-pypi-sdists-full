from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dev_request_list import DevRequestList
from ...models.dev_request_status import DevRequestStatus
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: DevRequestStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/dev-requests",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DevRequestList | Error | None:
    if response.status_code == 200:
        response_200 = DevRequestList.from_dict(response.json())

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
) -> Response[DevRequestList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: DevRequestStatus | Unset = UNSET,
) -> Response[DevRequestList | Error]:
    """The fix-request queue, with AI drafts (staff).

     Every fix request, newest first, optionally one `status`. Staff rows add the AI draft (summary,
    likely cause, steps, tasks in 15-minute blocks with reasons, calibration on real logged time),
    `flagged_large` (over 2 hours) and `auto_sent`. Requires staff + `tickets.view`.

    Args:
        status (DevRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequestList | Error]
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
    status: DevRequestStatus | Unset = UNSET,
) -> DevRequestList | Error | None:
    """The fix-request queue, with AI drafts (staff).

     Every fix request, newest first, optionally one `status`. Staff rows add the AI draft (summary,
    likely cause, steps, tasks in 15-minute blocks with reasons, calibration on real logged time),
    `flagged_large` (over 2 hours) and `auto_sent`. Requires staff + `tickets.view`.

    Args:
        status (DevRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequestList | Error
    """

    return sync_detailed(
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: DevRequestStatus | Unset = UNSET,
) -> Response[DevRequestList | Error]:
    """The fix-request queue, with AI drafts (staff).

     Every fix request, newest first, optionally one `status`. Staff rows add the AI draft (summary,
    likely cause, steps, tasks in 15-minute blocks with reasons, calibration on real logged time),
    `flagged_large` (over 2 hours) and `auto_sent`. Requires staff + `tickets.view`.

    Args:
        status (DevRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DevRequestList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: DevRequestStatus | Unset = UNSET,
) -> DevRequestList | Error | None:
    """The fix-request queue, with AI drafts (staff).

     Every fix request, newest first, optionally one `status`. Staff rows add the AI draft (summary,
    likely cause, steps, tasks in 15-minute blocks with reasons, calibration on real logged time),
    `flagged_large` (over 2 hours) and `auto_sent`. Requires staff + `tickets.view`.

    Args:
        status (DevRequestStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DevRequestList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
        )
    ).parsed
