from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_run import ContentRun
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    run_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/runs/{run_id}/resume".format(
            run_id=quote(str(run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContentRun | Error | None:
    if response.status_code == 200:
        response_200 = ContentRun.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ContentRun | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContentRun | Error]:
    """Retry the sites that failed — never the ones that worked.

     Puts a paused or partly-done run back to work on **its failures only**. The posts that already
    published stay published and are never touched again; a site that succeeded cannot be attempted a
    second time, because duplicate content on a private network is a footprint rather than an
    inconvenience. Gated on `links.edit`.

    ⛔ `skipped` items are not revived: a skip means the site is suspended, has no CMS, or has moved to
    another account, and retrying it would fail identically — or, after a transfer, would publish the
    previous owner's content onto somebody else's domain.

    Refused with 422 if the run is still going, or if nothing failed. Read `resumable` on the run before
    offering the button.

    ⛔ Pressing this is usually unnecessary. A paused run re-probes what stopped it and restarts itself
    the moment the cause is gone — including after a replaced key or a topped-up balance.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRun | Error]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContentRun | Error | None:
    """Retry the sites that failed — never the ones that worked.

     Puts a paused or partly-done run back to work on **its failures only**. The posts that already
    published stay published and are never touched again; a site that succeeded cannot be attempted a
    second time, because duplicate content on a private network is a footprint rather than an
    inconvenience. Gated on `links.edit`.

    ⛔ `skipped` items are not revived: a skip means the site is suspended, has no CMS, or has moved to
    another account, and retrying it would fail identically — or, after a transfer, would publish the
    previous owner's content onto somebody else's domain.

    Refused with 422 if the run is still going, or if nothing failed. Read `resumable` on the run before
    offering the button.

    ⛔ Pressing this is usually unnecessary. A paused run re-probes what stopped it and restarts itself
    the moment the cause is gone — including after a replaced key or a topped-up balance.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRun | Error
    """

    return sync_detailed(
        run_id=run_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContentRun | Error]:
    """Retry the sites that failed — never the ones that worked.

     Puts a paused or partly-done run back to work on **its failures only**. The posts that already
    published stay published and are never touched again; a site that succeeded cannot be attempted a
    second time, because duplicate content on a private network is a footprint rather than an
    inconvenience. Gated on `links.edit`.

    ⛔ `skipped` items are not revived: a skip means the site is suspended, has no CMS, or has moved to
    another account, and retrying it would fail identically — or, after a transfer, would publish the
    previous owner's content onto somebody else's domain.

    Refused with 422 if the run is still going, or if nothing failed. Read `resumable` on the run before
    offering the button.

    ⛔ Pressing this is usually unnecessary. A paused run re-probes what stopped it and restarts itself
    the moment the cause is gone — including after a replaced key or a topped-up balance.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRun | Error]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContentRun | Error | None:
    """Retry the sites that failed — never the ones that worked.

     Puts a paused or partly-done run back to work on **its failures only**. The posts that already
    published stay published and are never touched again; a site that succeeded cannot be attempted a
    second time, because duplicate content on a private network is a footprint rather than an
    inconvenience. Gated on `links.edit`.

    ⛔ `skipped` items are not revived: a skip means the site is suspended, has no CMS, or has moved to
    another account, and retrying it would fail identically — or, after a transfer, would publish the
    previous owner's content onto somebody else's domain.

    Refused with 422 if the run is still going, or if nothing failed. Read `resumable` on the run before
    offering the button.

    ⛔ Pressing this is usually unnecessary. A paused run re-probes what stopped it and restarts itself
    the moment the cause is gone — including after a replaced key or a topped-up balance.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRun | Error
    """

    return (
        await asyncio_detailed(
            run_id=run_id,
            client=client,
        )
    ).parsed
