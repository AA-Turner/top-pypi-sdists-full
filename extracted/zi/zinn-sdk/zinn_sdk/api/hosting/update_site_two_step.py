from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_two_step import SiteTwoStep
from ...models.site_two_step_update import SiteTwoStepUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteTwoStepUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/two-step".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTwoStep | None:
    if response.status_code == 202:
        response_202 = SiteTwoStep.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteTwoStep]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTwoStepUpdate,
) -> Response[Error | SiteTwoStep]:
    """Switch two-step sign-in on or off for a WordPress site.

     Answers `202`: the request is saved and the change runs as a background job (it writes or removes
    the site's plugin). Poll the `GET` while `busy`. Switching off removes the plugin only: users keep
    their set-up, so switching it back on needs no one to set it up again. `409` while an earlier change
    is still running, or when the site cannot carry it. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTwoStepUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTwoStep]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTwoStepUpdate,
) -> Error | SiteTwoStep | None:
    """Switch two-step sign-in on or off for a WordPress site.

     Answers `202`: the request is saved and the change runs as a background job (it writes or removes
    the site's plugin). Poll the `GET` while `busy`. Switching off removes the plugin only: users keep
    their set-up, so switching it back on needs no one to set it up again. `409` while an earlier change
    is still running, or when the site cannot carry it. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTwoStepUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTwoStep
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTwoStepUpdate,
) -> Response[Error | SiteTwoStep]:
    """Switch two-step sign-in on or off for a WordPress site.

     Answers `202`: the request is saved and the change runs as a background job (it writes or removes
    the site's plugin). Poll the `GET` while `busy`. Switching off removes the plugin only: users keep
    their set-up, so switching it back on needs no one to set it up again. `409` while an earlier change
    is still running, or when the site cannot carry it. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTwoStepUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTwoStep]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteTwoStepUpdate,
) -> Error | SiteTwoStep | None:
    """Switch two-step sign-in on or off for a WordPress site.

     Answers `202`: the request is saved and the change runs as a background job (it writes or removes
    the site's plugin). Poll the `GET` while `busy`. Switching off removes the plugin only: users keep
    their set-up, so switching it back on needs no one to set it up again. `409` while an earlier change
    is still running, or when the site cannot carry it. Audit-logged. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteTwoStepUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTwoStep
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
