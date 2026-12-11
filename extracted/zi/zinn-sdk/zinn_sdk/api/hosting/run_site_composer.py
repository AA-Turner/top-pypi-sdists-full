from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.composer_run import ComposerRun
from ...models.error import Error
from ...models.run_site_composer_body import RunSiteComposerBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: RunSiteComposerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/composer".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComposerRun | Error | None:
    if response.status_code == 200:
        response_200 = ComposerRun.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ComposerRun | Error]:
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
    body: RunSiteComposerBody,
) -> Response[ComposerRun | Error]:
    """Run one allow-listed Composer command on a site.

     Runs ONE Composer line as the site's account in its cage, with a 300-second limit, in the site's
    document root, or in its parent folder when only the parent holds `composer.json`. Composer runs
    non-interactively and without package scripts (`--no-scripts` is added to every command that would
    run them). The line passes an allow-list first: `config`, `global`, `exec`, `run-script`, `create-
    project`, `self-update`, `--working-dir`/`-d` and any shell syntax are refused with **422** and a
    translated refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    needs `allow_write: true`; without it the answer is 422 `needs_confirmation`.

    **200 even when Composer exits non-zero**: what it printed is the answer. Each run is audit-logged
    as `site.composer_run` with the arguments and the exit code, never the output. **409** when the site
    is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteComposerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComposerRun | Error]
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
    body: RunSiteComposerBody,
) -> ComposerRun | Error | None:
    """Run one allow-listed Composer command on a site.

     Runs ONE Composer line as the site's account in its cage, with a 300-second limit, in the site's
    document root, or in its parent folder when only the parent holds `composer.json`. Composer runs
    non-interactively and without package scripts (`--no-scripts` is added to every command that would
    run them). The line passes an allow-list first: `config`, `global`, `exec`, `run-script`, `create-
    project`, `self-update`, `--working-dir`/`-d` and any shell syntax are refused with **422** and a
    translated refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    needs `allow_write: true`; without it the answer is 422 `needs_confirmation`.

    **200 even when Composer exits non-zero**: what it printed is the answer. Each run is audit-logged
    as `site.composer_run` with the arguments and the exit code, never the output. **409** when the site
    is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteComposerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComposerRun | Error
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
    body: RunSiteComposerBody,
) -> Response[ComposerRun | Error]:
    """Run one allow-listed Composer command on a site.

     Runs ONE Composer line as the site's account in its cage, with a 300-second limit, in the site's
    document root, or in its parent folder when only the parent holds `composer.json`. Composer runs
    non-interactively and without package scripts (`--no-scripts` is added to every command that would
    run them). The line passes an allow-list first: `config`, `global`, `exec`, `run-script`, `create-
    project`, `self-update`, `--working-dir`/`-d` and any shell syntax are refused with **422** and a
    translated refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    needs `allow_write: true`; without it the answer is 422 `needs_confirmation`.

    **200 even when Composer exits non-zero**: what it printed is the answer. Each run is audit-logged
    as `site.composer_run` with the arguments and the exit code, never the output. **409** when the site
    is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteComposerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComposerRun | Error]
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
    body: RunSiteComposerBody,
) -> ComposerRun | Error | None:
    """Run one allow-listed Composer command on a site.

     Runs ONE Composer line as the site's account in its cage, with a 300-second limit, in the site's
    document root, or in its parent folder when only the parent holds `composer.json`. Composer runs
    non-interactively and without package scripts (`--no-scripts` is added to every command that would
    run them). The line passes an allow-list first: `config`, `global`, `exec`, `run-script`, `create-
    project`, `self-update`, `--working-dir`/`-d` and any shell syntax are refused with **422** and a
    translated refusal (`error.refusal.key` `refusal.appCli.*`) before a server is reached. A write
    needs `allow_write: true`; without it the answer is 422 `needs_confirmation`.

    **200 even when Composer exits non-zero**: what it printed is the answer. Each run is audit-logged
    as `site.composer_run` with the arguments and the exit code, never the output. **409** when the site
    is not serving; **503** when its server did not answer.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RunSiteComposerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComposerRun | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
