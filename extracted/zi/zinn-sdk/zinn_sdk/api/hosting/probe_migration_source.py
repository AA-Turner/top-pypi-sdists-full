from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_credentials import MigrationCredentials
from ...models.migration_probe_state import MigrationProbeState
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: MigrationCredentials,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/migrations/probe".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationProbeState | None:
    if response.status_code == 202:
        response_202 = MigrationProbeState.from_dict(response.json())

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
) -> Response[Error | MigrationProbeState]:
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
    body: MigrationCredentials,
) -> Response[Error | MigrationProbeState]:
    """Sign in to the old host and show what is there.

     The migration form's preview: authenticates against the source and enumerates the estate **without
    creating a job**. Run while the customer is still on the screen, which is the whole design — a wrong
    password becomes a form error instead of a job that fails an hour later, and the customer confirms
    what is about to move before anything is committed. It is also where the mail precondition is
    discovered early enough to be fixable.

    Read `unavailable` before believing an empty list: it names what we could not look at, and "there is
    no mail here" and "this login cannot see mail" are opposite answers. Refusals arrive as 422 with a
    machine `code` per detail row (`source_credentials_rejected`, `source_unreachable`,
    `source_port_unreachable`, `source_host_not_public`, `plesk_needs_admin_credentials`,
    `credential_required`, `source_check_timed_out`), so the dashboard localises them rather than
    showing engine English. `source_check_timed_out` means our own request time ran out mid-check: the
    host answered and the login was not refused, so it is never reported as `source_unreachable`. A
    panel's shell proof is never run in this request; the migration job proves it.
    `source_port_unreachable` is returned within ~8 s when nothing accepts a TCP connection on the
    source's port, and carries two more rows with the same code: `field: port` and `field: addresses`
    (our outbound IPv4 addresses, read live from the cluster, for the customer's host to allow).
    `source_admin_login_needs_subscription_login` (a Plesk administrator login: the copy needs the
    subscription's own FTP/SSH login, named in `field: logins`) and `source_login_attempts_paused`
    (after 2 refused logins to one host inside 10 minutes no further login is tried, so the source's
    brute-force guard never bans us; `field: minutes`) are refusals too. `source_file_access_refused`:
    the control panel accepted the login but SSH and FTP both refused it (the password is right; SSH or
    FTP access is off for the account). When only SSH refuses (or the login has no shell and no SFTP),
    files move over FTP and the database is read through the same one-time PHP helper an `ftp` source
    uses (docs/1296), deleted straight after and verified gone over FTP; when the helper cannot read it,
    `unavailable` names the helper's reason. What does not fit in this request (the walk, the helper) is
    deferred to the job and the preview says `truncated`.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server,
    and a `GET` would put it in a query string — browser history, proxy logs, access logs. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationCredentials): Where to pull from, and how to sign in. ⛔⛔ **These are live
            credentials for a third party's production server.** They are written straight to the
            platform's secret store, referenced from the job by a Vault path, deleted when the job
            ends, and are never returned by any endpoint, never written to an audit record and never
            quoted in an error. The job row keeps the **hostname only**.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationProbeState]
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
    body: MigrationCredentials,
) -> Error | MigrationProbeState | None:
    """Sign in to the old host and show what is there.

     The migration form's preview: authenticates against the source and enumerates the estate **without
    creating a job**. Run while the customer is still on the screen, which is the whole design — a wrong
    password becomes a form error instead of a job that fails an hour later, and the customer confirms
    what is about to move before anything is committed. It is also where the mail precondition is
    discovered early enough to be fixable.

    Read `unavailable` before believing an empty list: it names what we could not look at, and "there is
    no mail here" and "this login cannot see mail" are opposite answers. Refusals arrive as 422 with a
    machine `code` per detail row (`source_credentials_rejected`, `source_unreachable`,
    `source_port_unreachable`, `source_host_not_public`, `plesk_needs_admin_credentials`,
    `credential_required`, `source_check_timed_out`), so the dashboard localises them rather than
    showing engine English. `source_check_timed_out` means our own request time ran out mid-check: the
    host answered and the login was not refused, so it is never reported as `source_unreachable`. A
    panel's shell proof is never run in this request; the migration job proves it.
    `source_port_unreachable` is returned within ~8 s when nothing accepts a TCP connection on the
    source's port, and carries two more rows with the same code: `field: port` and `field: addresses`
    (our outbound IPv4 addresses, read live from the cluster, for the customer's host to allow).
    `source_admin_login_needs_subscription_login` (a Plesk administrator login: the copy needs the
    subscription's own FTP/SSH login, named in `field: logins`) and `source_login_attempts_paused`
    (after 2 refused logins to one host inside 10 minutes no further login is tried, so the source's
    brute-force guard never bans us; `field: minutes`) are refusals too. `source_file_access_refused`:
    the control panel accepted the login but SSH and FTP both refused it (the password is right; SSH or
    FTP access is off for the account). When only SSH refuses (or the login has no shell and no SFTP),
    files move over FTP and the database is read through the same one-time PHP helper an `ftp` source
    uses (docs/1296), deleted straight after and verified gone over FTP; when the helper cannot read it,
    `unavailable` names the helper's reason. What does not fit in this request (the walk, the helper) is
    deferred to the job and the preview says `truncated`.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server,
    and a `GET` would put it in a query string — browser history, proxy logs, access logs. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationCredentials): Where to pull from, and how to sign in. ⛔⛔ **These are live
            credentials for a third party's production server.** They are written straight to the
            platform's secret store, referenced from the job by a Vault path, deleted when the job
            ends, and are never returned by any endpoint, never written to an audit record and never
            quoted in an error. The job row keeps the **hostname only**.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationProbeState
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
    body: MigrationCredentials,
) -> Response[Error | MigrationProbeState]:
    """Sign in to the old host and show what is there.

     The migration form's preview: authenticates against the source and enumerates the estate **without
    creating a job**. Run while the customer is still on the screen, which is the whole design — a wrong
    password becomes a form error instead of a job that fails an hour later, and the customer confirms
    what is about to move before anything is committed. It is also where the mail precondition is
    discovered early enough to be fixable.

    Read `unavailable` before believing an empty list: it names what we could not look at, and "there is
    no mail here" and "this login cannot see mail" are opposite answers. Refusals arrive as 422 with a
    machine `code` per detail row (`source_credentials_rejected`, `source_unreachable`,
    `source_port_unreachable`, `source_host_not_public`, `plesk_needs_admin_credentials`,
    `credential_required`, `source_check_timed_out`), so the dashboard localises them rather than
    showing engine English. `source_check_timed_out` means our own request time ran out mid-check: the
    host answered and the login was not refused, so it is never reported as `source_unreachable`. A
    panel's shell proof is never run in this request; the migration job proves it.
    `source_port_unreachable` is returned within ~8 s when nothing accepts a TCP connection on the
    source's port, and carries two more rows with the same code: `field: port` and `field: addresses`
    (our outbound IPv4 addresses, read live from the cluster, for the customer's host to allow).
    `source_admin_login_needs_subscription_login` (a Plesk administrator login: the copy needs the
    subscription's own FTP/SSH login, named in `field: logins`) and `source_login_attempts_paused`
    (after 2 refused logins to one host inside 10 minutes no further login is tried, so the source's
    brute-force guard never bans us; `field: minutes`) are refusals too. `source_file_access_refused`:
    the control panel accepted the login but SSH and FTP both refused it (the password is right; SSH or
    FTP access is off for the account). When only SSH refuses (or the login has no shell and no SFTP),
    files move over FTP and the database is read through the same one-time PHP helper an `ftp` source
    uses (docs/1296), deleted straight after and verified gone over FTP; when the helper cannot read it,
    `unavailable` names the helper's reason. What does not fit in this request (the walk, the helper) is
    deferred to the job and the preview says `truncated`.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server,
    and a `GET` would put it in a query string — browser history, proxy logs, access logs. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationCredentials): Where to pull from, and how to sign in. ⛔⛔ **These are live
            credentials for a third party's production server.** They are written straight to the
            platform's secret store, referenced from the job by a Vault path, deleted when the job
            ends, and are never returned by any endpoint, never written to an audit record and never
            quoted in an error. The job row keeps the **hostname only**.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationProbeState]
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
    body: MigrationCredentials,
) -> Error | MigrationProbeState | None:
    """Sign in to the old host and show what is there.

     The migration form's preview: authenticates against the source and enumerates the estate **without
    creating a job**. Run while the customer is still on the screen, which is the whole design — a wrong
    password becomes a form error instead of a job that fails an hour later, and the customer confirms
    what is about to move before anything is committed. It is also where the mail precondition is
    discovered early enough to be fixable.

    Read `unavailable` before believing an empty list: it names what we could not look at, and "there is
    no mail here" and "this login cannot see mail" are opposite answers. Refusals arrive as 422 with a
    machine `code` per detail row (`source_credentials_rejected`, `source_unreachable`,
    `source_port_unreachable`, `source_host_not_public`, `plesk_needs_admin_credentials`,
    `credential_required`, `source_check_timed_out`), so the dashboard localises them rather than
    showing engine English. `source_check_timed_out` means our own request time ran out mid-check: the
    host answered and the login was not refused, so it is never reported as `source_unreachable`. A
    panel's shell proof is never run in this request; the migration job proves it.
    `source_port_unreachable` is returned within ~8 s when nothing accepts a TCP connection on the
    source's port, and carries two more rows with the same code: `field: port` and `field: addresses`
    (our outbound IPv4 addresses, read live from the cluster, for the customer's host to allow).
    `source_admin_login_needs_subscription_login` (a Plesk administrator login: the copy needs the
    subscription's own FTP/SSH login, named in `field: logins`) and `source_login_attempts_paused`
    (after 2 refused logins to one host inside 10 minutes no further login is tried, so the source's
    brute-force guard never bans us; `field: minutes`) are refusals too. `source_file_access_refused`:
    the control panel accepted the login but SSH and FTP both refused it (the password is right; SSH or
    FTP access is off for the account). When only SSH refuses (or the login has no shell and no SFTP),
    files move over FTP and the database is read through the same one-time PHP helper an `ftp` source
    uses (docs/1296), deleted straight after and verified gone over FTP; when the helper cannot read it,
    `unavailable` names the helper's reason. What does not fit in this request (the walk, the helper) is
    deferred to the job and the preview says `truncated`.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server,
    and a `GET` would put it in a query string — browser history, proxy logs, access logs. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationCredentials): Where to pull from, and how to sign in. ⛔⛔ **These are live
            credentials for a third party's production server.** They are written straight to the
            platform's secret store, referenced from the job by a Vault path, deleted when the job
            ends, and are never returned by any endpoint, never written to an audit record and never
            quoted in an error. The job row keeps the **hostname only**.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationProbeState
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
