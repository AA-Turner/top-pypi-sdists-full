from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.rename_cancel_accepted import RenameCancelAccepted
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/rename-domain".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RenameCancelAccepted | None:
    if response.status_code == 202:
        response_202 = RenameCancelAccepted.from_dict(response.json())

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
) -> Response[Error | RenameCancelAccepted]:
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
) -> Response[Error | RenameCancelAccepted]:
    """Cancel a domain change that is still waiting.

     Cancels the site's rename saga while it is still WAITING — for the new name to be pointed at the
    site (`waiting_for`) or for its certificate (`waiting_for_certificate`), or paused after a failure
    on our side before it tries again (`retrying`), or still preparing the new name before any wait (the
    run answers it has not started switching). The saga undoes the zones it prepared for the new name
    and ends; the site stays on its current address, which never stopped working. Returns `202 Accepted`
    with `status: cancelling` — the undo runs in the saga, so read `getSiteRenameStatus` until nothing
    is waiting. `409` with `refusal.rename.nothingToCancel` when no change is waiting (none running, or
    one already past its wait and finishing — it cannot be stopped half-way). Writes the
    `site.domain.rename_cancelled` audit row. Requires `sites.create` (the same authority that starts a
    change).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenameCancelAccepted]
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
) -> Error | RenameCancelAccepted | None:
    """Cancel a domain change that is still waiting.

     Cancels the site's rename saga while it is still WAITING — for the new name to be pointed at the
    site (`waiting_for`) or for its certificate (`waiting_for_certificate`), or paused after a failure
    on our side before it tries again (`retrying`), or still preparing the new name before any wait (the
    run answers it has not started switching). The saga undoes the zones it prepared for the new name
    and ends; the site stays on its current address, which never stopped working. Returns `202 Accepted`
    with `status: cancelling` — the undo runs in the saga, so read `getSiteRenameStatus` until nothing
    is waiting. `409` with `refusal.rename.nothingToCancel` when no change is waiting (none running, or
    one already past its wait and finishing — it cannot be stopped half-way). Writes the
    `site.domain.rename_cancelled` audit row. Requires `sites.create` (the same authority that starts a
    change).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenameCancelAccepted
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RenameCancelAccepted]:
    """Cancel a domain change that is still waiting.

     Cancels the site's rename saga while it is still WAITING — for the new name to be pointed at the
    site (`waiting_for`) or for its certificate (`waiting_for_certificate`), or paused after a failure
    on our side before it tries again (`retrying`), or still preparing the new name before any wait (the
    run answers it has not started switching). The saga undoes the zones it prepared for the new name
    and ends; the site stays on its current address, which never stopped working. Returns `202 Accepted`
    with `status: cancelling` — the undo runs in the saga, so read `getSiteRenameStatus` until nothing
    is waiting. `409` with `refusal.rename.nothingToCancel` when no change is waiting (none running, or
    one already past its wait and finishing — it cannot be stopped half-way). Writes the
    `site.domain.rename_cancelled` audit row. Requires `sites.create` (the same authority that starts a
    change).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenameCancelAccepted]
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
) -> Error | RenameCancelAccepted | None:
    """Cancel a domain change that is still waiting.

     Cancels the site's rename saga while it is still WAITING — for the new name to be pointed at the
    site (`waiting_for`) or for its certificate (`waiting_for_certificate`), or paused after a failure
    on our side before it tries again (`retrying`), or still preparing the new name before any wait (the
    run answers it has not started switching). The saga undoes the zones it prepared for the new name
    and ends; the site stays on its current address, which never stopped working. Returns `202 Accepted`
    with `status: cancelling` — the undo runs in the saga, so read `getSiteRenameStatus` until nothing
    is waiting. `409` with `refusal.rename.nothingToCancel` when no change is waiting (none running, or
    one already past its wait and finishing — it cannot be stopped half-way). Writes the
    `site.domain.rename_cancelled` audit row. Requires `sites.create` (the same authority that starts a
    change).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenameCancelAccepted
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
