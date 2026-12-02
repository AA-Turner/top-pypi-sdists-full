from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_run_own_plugin_updates_body import AdminRunOwnPluginUpdatesBody
from ...models.admin_run_own_plugin_updates_response_202 import AdminRunOwnPluginUpdatesResponse202
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AdminRunOwnPluginUpdatesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-updates/run",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminRunOwnPluginUpdatesResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = AdminRunOwnPluginUpdatesResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminRunOwnPluginUpdatesResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminRunOwnPluginUpdatesBody | Unset = UNSET,
) -> Response[AdminRunOwnPluginUpdatesResponse202 | Error]:
    """Start a checked update pass now (staff).

     Starts the same pass the schedule runs. With `site_ids`, only those sites are checked and updated
    (each still checked before and after, and rolled back on any difference). Requires staff
    `wpplugins.publish`.

    Args:
        body (AdminRunOwnPluginUpdatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminRunOwnPluginUpdatesResponse202 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminRunOwnPluginUpdatesBody | Unset = UNSET,
) -> AdminRunOwnPluginUpdatesResponse202 | Error | None:
    """Start a checked update pass now (staff).

     Starts the same pass the schedule runs. With `site_ids`, only those sites are checked and updated
    (each still checked before and after, and rolled back on any difference). Requires staff
    `wpplugins.publish`.

    Args:
        body (AdminRunOwnPluginUpdatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminRunOwnPluginUpdatesResponse202 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminRunOwnPluginUpdatesBody | Unset = UNSET,
) -> Response[AdminRunOwnPluginUpdatesResponse202 | Error]:
    """Start a checked update pass now (staff).

     Starts the same pass the schedule runs. With `site_ids`, only those sites are checked and updated
    (each still checked before and after, and rolled back on any difference). Requires staff
    `wpplugins.publish`.

    Args:
        body (AdminRunOwnPluginUpdatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminRunOwnPluginUpdatesResponse202 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminRunOwnPluginUpdatesBody | Unset = UNSET,
) -> AdminRunOwnPluginUpdatesResponse202 | Error | None:
    """Start a checked update pass now (staff).

     Starts the same pass the schedule runs. With `site_ids`, only those sites are checked and updated
    (each still checked before and after, and rolled back on any difference). Requires staff
    `wpplugins.publish`.

    Args:
        body (AdminRunOwnPluginUpdatesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminRunOwnPluginUpdatesResponse202 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
