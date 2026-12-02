from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_deletion import SiteDeletion
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/deletion".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteDeletion | None:
    if response.status_code == 200:
        response_200 = SiteDeletion.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteDeletion]:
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
) -> Response[Error | SiteDeletion]:
    """Stop a site's scheduled deletion.

     Cancels the countdown and returns the site's deletion state, which will read `none`. Takes no body.

    Scheduled backups paused while the deletion was scheduled; a successful cancel resumes them by
    queuing an immediate backup of the site (when its plan includes daily backups), which appears in
    `getSiteBackups` with trigger `scheduled` and does not use the on-demand allowance.

    ⛔ **`DELETE` on the *deletion*, not `POST …/cancel`.** The resource being removed is the scheduled
    request, and giving the undo its own noun means no request body can ever turn a cancel into a delete
    by being slightly wrong.

    The teardown is stopped **before** the row is marked cancelled, never the other way round: a failed
    stop leaves a still-scheduled row the customer can retry, while the reverse leaves a row saying
    "cancelled" above a workflow that deletes their site. `422` when nothing is scheduled or the
    teardown has already started; `503` when the stop could not be performed, in which case the deletion
    is still scheduled and the request is safe to repeat.

    `404` for a site with no vendor hosting package, or one that is not theirs. Requires `sites.view`
    **and** `sites.delete`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletion]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDeletion | None:
    """Stop a site's scheduled deletion.

     Cancels the countdown and returns the site's deletion state, which will read `none`. Takes no body.

    Scheduled backups paused while the deletion was scheduled; a successful cancel resumes them by
    queuing an immediate backup of the site (when its plan includes daily backups), which appears in
    `getSiteBackups` with trigger `scheduled` and does not use the on-demand allowance.

    ⛔ **`DELETE` on the *deletion*, not `POST …/cancel`.** The resource being removed is the scheduled
    request, and giving the undo its own noun means no request body can ever turn a cancel into a delete
    by being slightly wrong.

    The teardown is stopped **before** the row is marked cancelled, never the other way round: a failed
    stop leaves a still-scheduled row the customer can retry, while the reverse leaves a row saying
    "cancelled" above a workflow that deletes their site. `422` when nothing is scheduled or the
    teardown has already started; `503` when the stop could not be performed, in which case the deletion
    is still scheduled and the request is safe to repeat.

    `404` for a site with no vendor hosting package, or one that is not theirs. Requires `sites.view`
    **and** `sites.delete`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletion
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDeletion]:
    """Stop a site's scheduled deletion.

     Cancels the countdown and returns the site's deletion state, which will read `none`. Takes no body.

    Scheduled backups paused while the deletion was scheduled; a successful cancel resumes them by
    queuing an immediate backup of the site (when its plan includes daily backups), which appears in
    `getSiteBackups` with trigger `scheduled` and does not use the on-demand allowance.

    ⛔ **`DELETE` on the *deletion*, not `POST …/cancel`.** The resource being removed is the scheduled
    request, and giving the undo its own noun means no request body can ever turn a cancel into a delete
    by being slightly wrong.

    The teardown is stopped **before** the row is marked cancelled, never the other way round: a failed
    stop leaves a still-scheduled row the customer can retry, while the reverse leaves a row saying
    "cancelled" above a workflow that deletes their site. `422` when nothing is scheduled or the
    teardown has already started; `503` when the stop could not be performed, in which case the deletion
    is still scheduled and the request is safe to repeat.

    `404` for a site with no vendor hosting package, or one that is not theirs. Requires `sites.view`
    **and** `sites.delete`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeletion]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDeletion | None:
    """Stop a site's scheduled deletion.

     Cancels the countdown and returns the site's deletion state, which will read `none`. Takes no body.

    Scheduled backups paused while the deletion was scheduled; a successful cancel resumes them by
    queuing an immediate backup of the site (when its plan includes daily backups), which appears in
    `getSiteBackups` with trigger `scheduled` and does not use the on-demand allowance.

    ⛔ **`DELETE` on the *deletion*, not `POST …/cancel`.** The resource being removed is the scheduled
    request, and giving the undo its own noun means no request body can ever turn a cancel into a delete
    by being slightly wrong.

    The teardown is stopped **before** the row is marked cancelled, never the other way round: a failed
    stop leaves a still-scheduled row the customer can retry, while the reverse leaves a row saying
    "cancelled" above a workflow that deletes their site. `422` when nothing is scheduled or the
    teardown has already started; `503` when the stop could not be performed, in which case the deletion
    is still scheduled and the request is safe to repeat.

    `404` for a site with no vendor hosting package, or one that is not theirs. Requires `sites.view`
    **and** `sites.delete`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeletion
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
