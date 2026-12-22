from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_restore_test_run import SiteRestoreTestRun
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/restore-test".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteRestoreTestRun | None:
    if response.status_code == 202:
        response_202 = SiteRestoreTestRun.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteRestoreTestRun]:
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
) -> Response[Error | SiteRestoreTestRun]:
    """Run a restore test of a site's newest backup now.

     The same scratch restore test the platform runs weekly, on request. Nothing live is touched and
    nothing is billed. The job runs in the background; read the result from the `GET` of this path.
    Answers `202` whether or not a job was published: `queued` says which, and `reason` is `recent` (a
    test was already requested for this site in the last hour) or `not_in_good_standing` (the account is
    not in good standing, so nothing is run). Audited as `site.restore_test_requested`. Requires
    `hosting.backup.manage`. A site the caller cannot see is a 404.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRestoreTestRun]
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
) -> Error | SiteRestoreTestRun | None:
    """Run a restore test of a site's newest backup now.

     The same scratch restore test the platform runs weekly, on request. Nothing live is touched and
    nothing is billed. The job runs in the background; read the result from the `GET` of this path.
    Answers `202` whether or not a job was published: `queued` says which, and `reason` is `recent` (a
    test was already requested for this site in the last hour) or `not_in_good_standing` (the account is
    not in good standing, so nothing is run). Audited as `site.restore_test_requested`. Requires
    `hosting.backup.manage`. A site the caller cannot see is a 404.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRestoreTestRun
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteRestoreTestRun]:
    """Run a restore test of a site's newest backup now.

     The same scratch restore test the platform runs weekly, on request. Nothing live is touched and
    nothing is billed. The job runs in the background; read the result from the `GET` of this path.
    Answers `202` whether or not a job was published: `queued` says which, and `reason` is `recent` (a
    test was already requested for this site in the last hour) or `not_in_good_standing` (the account is
    not in good standing, so nothing is run). Audited as `site.restore_test_requested`. Requires
    `hosting.backup.manage`. A site the caller cannot see is a 404.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRestoreTestRun]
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
) -> Error | SiteRestoreTestRun | None:
    """Run a restore test of a site's newest backup now.

     The same scratch restore test the platform runs weekly, on request. Nothing live is touched and
    nothing is billed. The job runs in the background; read the result from the `GET` of this path.
    Answers `202` whether or not a job was published: `queued` says which, and `reason` is `recent` (a
    test was already requested for this site in the last hour) or `not_in_good_standing` (the account is
    not in good standing, so nothing is run). Audited as `site.restore_test_requested`. Requires
    `hosting.backup.manage`. A site the caller cannot see is a 404.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRestoreTestRun
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
