from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_owner_notices_dry_run import GetAdminOwnerNoticesDryRun
from ...models.get_admin_owner_notices_response_200 import GetAdminOwnerNoticesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    dry_run: GetAdminOwnerNoticesDryRun | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_dry_run: str | Unset = UNSET
    if not isinstance(dry_run, Unset):
        json_dry_run = dry_run.value

    params["dry_run"] = json_dry_run

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/owner-notices",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminOwnerNoticesResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminOwnerNoticesResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminOwnerNoticesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    dry_run: GetAdminOwnerNoticesDryRun | Unset = UNSET,
) -> Response[Error | GetAdminOwnerNoticesResponse200]:
    """The owner-notice switches (all off by default), and who would get what.

     With `dry_run=1` the response also lists every notice that would be sent right now with every switch
    treated as on — the list read before switching one on. Requires staff + `plans.edit`.

    Args:
        dry_run (GetAdminOwnerNoticesDryRun | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminOwnerNoticesResponse200]
    """

    kwargs = _get_kwargs(
        dry_run=dry_run,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    dry_run: GetAdminOwnerNoticesDryRun | Unset = UNSET,
) -> Error | GetAdminOwnerNoticesResponse200 | None:
    """The owner-notice switches (all off by default), and who would get what.

     With `dry_run=1` the response also lists every notice that would be sent right now with every switch
    treated as on — the list read before switching one on. Requires staff + `plans.edit`.

    Args:
        dry_run (GetAdminOwnerNoticesDryRun | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminOwnerNoticesResponse200
    """

    return sync_detailed(
        client=client,
        dry_run=dry_run,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    dry_run: GetAdminOwnerNoticesDryRun | Unset = UNSET,
) -> Response[Error | GetAdminOwnerNoticesResponse200]:
    """The owner-notice switches (all off by default), and who would get what.

     With `dry_run=1` the response also lists every notice that would be sent right now with every switch
    treated as on — the list read before switching one on. Requires staff + `plans.edit`.

    Args:
        dry_run (GetAdminOwnerNoticesDryRun | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminOwnerNoticesResponse200]
    """

    kwargs = _get_kwargs(
        dry_run=dry_run,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    dry_run: GetAdminOwnerNoticesDryRun | Unset = UNSET,
) -> Error | GetAdminOwnerNoticesResponse200 | None:
    """The owner-notice switches (all off by default), and who would get what.

     With `dry_run=1` the response also lists every notice that would be sent right now with every switch
    treated as on — the list read before switching one on. Requires staff + `plans.edit`.

    Args:
        dry_run (GetAdminOwnerNoticesDryRun | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminOwnerNoticesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            dry_run=dry_run,
        )
    ).parsed
