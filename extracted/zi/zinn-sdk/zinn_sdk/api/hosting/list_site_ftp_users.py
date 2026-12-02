from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ftp_user_list import SiteFtpUserList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ftp-users".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteFtpUserList | None:
    if response.status_code == 200:
        response_200 = SiteFtpUserList.from_dict(response.json())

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
) -> Response[Error | SiteFtpUserList]:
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
) -> Response[Error | SiteFtpUserList]:
    """List a site's FTP accounts.

     The FTP accounts on the site's hosting package, including the package's own primary account so the
    customer can see it exists. **No password is returned for any of them, and none can be read back**:
    the vendor does expose the primary account's live credentials in cleartext, and this platform
    deliberately never calls that endpoint.

    On our own fleet, a plan that includes SSH lists its **SSH account as the SFTP login** (`is_primary:
    true`, `credential: ssh`), with `host` and `port`: SFTP rides the plan's SSH keys there, so the
    login always exists and is never an SFTP-only account to switch on.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any FTP or database
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    `limit` is the **effective** ceiling — the lower of what the package permits and what the customer
    bought, with either side being unlimited yielding to the other. `permitted` and `can_create` are
    separate because the screen says different things: *"your plan does not include this"* is not *"you
    have used all of them"*.

    `404` for a site with no vendor hosting package, and for a deleted or deleting site (its accounts
    went with it; no server is asked). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUserList]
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
) -> Error | SiteFtpUserList | None:
    """List a site's FTP accounts.

     The FTP accounts on the site's hosting package, including the package's own primary account so the
    customer can see it exists. **No password is returned for any of them, and none can be read back**:
    the vendor does expose the primary account's live credentials in cleartext, and this platform
    deliberately never calls that endpoint.

    On our own fleet, a plan that includes SSH lists its **SSH account as the SFTP login** (`is_primary:
    true`, `credential: ssh`), with `host` and `port`: SFTP rides the plan's SSH keys there, so the
    login always exists and is never an SFTP-only account to switch on.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any FTP or database
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    `limit` is the **effective** ceiling — the lower of what the package permits and what the customer
    bought, with either side being unlimited yielding to the other. `permitted` and `can_create` are
    separate because the screen says different things: *"your plan does not include this"* is not *"you
    have used all of them"*.

    `404` for a site with no vendor hosting package, and for a deleted or deleting site (its accounts
    went with it; no server is asked). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUserList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteFtpUserList]:
    """List a site's FTP accounts.

     The FTP accounts on the site's hosting package, including the package's own primary account so the
    customer can see it exists. **No password is returned for any of them, and none can be read back**:
    the vendor does expose the primary account's live credentials in cleartext, and this platform
    deliberately never calls that endpoint.

    On our own fleet, a plan that includes SSH lists its **SSH account as the SFTP login** (`is_primary:
    true`, `credential: ssh`), with `host` and `port`: SFTP rides the plan's SSH keys there, so the
    login always exists and is never an SFTP-only account to switch on.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any FTP or database
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    `limit` is the **effective** ceiling — the lower of what the package permits and what the customer
    bought, with either side being unlimited yielding to the other. `permitted` and `can_create` are
    separate because the screen says different things: *"your plan does not include this"* is not *"you
    have used all of them"*.

    `404` for a site with no vendor hosting package, and for a deleted or deleting site (its accounts
    went with it; no server is asked). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFtpUserList]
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
) -> Error | SiteFtpUserList | None:
    """List a site's FTP accounts.

     The FTP accounts on the site's hosting package, including the package's own primary account so the
    customer can see it exists. **No password is returned for any of them, and none can be read back**:
    the vendor does expose the primary account's live credentials in cleartext, and this platform
    deliberately never calls that endpoint.

    On our own fleet, a plan that includes SSH lists its **SSH account as the SFTP login** (`is_primary:
    true`, `credential: ssh`), with `host` and `port`: SFTP rides the plan's SSH keys there, so the
    login always exists and is never an SFTP-only account to switch on.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any FTP or database
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    `limit` is the **effective** ceiling — the lower of what the package permits and what the customer
    bought, with either side being unlimited yielding to the other. `permitted` and `can_create` are
    separate because the screen says different things: *"your plan does not include this"* is not *"you
    have used all of them"*.

    `404` for a site with no vendor hosting package, and for a deleted or deleting site (its accounts
    went with it; no server is asked). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFtpUserList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
