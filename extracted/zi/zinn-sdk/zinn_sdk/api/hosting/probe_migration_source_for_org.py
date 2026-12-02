from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_credentials import MigrationCredentials
from ...models.migration_probe_state import MigrationProbeState
from ...types import Response


def _get_kwargs(
    *,
    body: MigrationCredentials,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/probe",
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
    *,
    client: AuthenticatedClient | Client,
    body: MigrationCredentials,
) -> Response[Error | MigrationProbeState]:
    """Sign in to the old host and show what is there, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/probe`, for the site-less
    `/migrations/new` form: authenticates against the source and enumerates it **without creating a site
    or a job**, and returns the same inventory.

    It exists because mail cannot move without a password per mailbox, no panel can read one out, and
    the customer can only be asked for the mailboxes the source actually holds once somebody has looked.
    `mailboxes_without_passwords` lists them; when a source cannot list mailboxes at all (Plesk to a
    subscription login) `unavailable` carries `site_migration:mailboxes: mailbox_passwords_required`,
    meaning *name each mailbox with its password*, not *mail cannot move*.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server.
    Name the organisation with `X-Zinn-Org` when you belong to more than one. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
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
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationCredentials,
) -> Error | MigrationProbeState | None:
    """Sign in to the old host and show what is there, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/probe`, for the site-less
    `/migrations/new` form: authenticates against the source and enumerates it **without creating a site
    or a job**, and returns the same inventory.

    It exists because mail cannot move without a password per mailbox, no panel can read one out, and
    the customer can only be asked for the mailboxes the source actually holds once somebody has looked.
    `mailboxes_without_passwords` lists them; when a source cannot list mailboxes at all (Plesk to a
    subscription login) `unavailable` carries `site_migration:mailboxes: mailbox_passwords_required`,
    meaning *name each mailbox with its password*, not *mail cannot move*.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server.
    Name the organisation with `X-Zinn-Org` when you belong to more than one. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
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
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationCredentials,
) -> Response[Error | MigrationProbeState]:
    """Sign in to the old host and show what is there, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/probe`, for the site-less
    `/migrations/new` form: authenticates against the source and enumerates it **without creating a site
    or a job**, and returns the same inventory.

    It exists because mail cannot move without a password per mailbox, no panel can read one out, and
    the customer can only be asked for the mailboxes the source actually holds once somebody has looked.
    `mailboxes_without_passwords` lists them; when a source cannot list mailboxes at all (Plesk to a
    subscription login) `unavailable` carries `site_migration:mailboxes: mailbox_passwords_required`,
    meaning *name each mailbox with its password*, not *mail cannot move*.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server.
    Name the organisation with `X-Zinn-Org` when you belong to more than one. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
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
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationCredentials,
) -> Error | MigrationProbeState | None:
    """Sign in to the old host and show what is there, with no site yet.

     The org-scoped twin of `POST /v1/sites/{siteId}/migrations/probe`, for the site-less
    `/migrations/new` form: authenticates against the source and enumerates it **without creating a site
    or a job**, and returns the same inventory.

    It exists because mail cannot move without a password per mailbox, no panel can read one out, and
    the customer can only be asked for the mailboxes the source actually holds once somebody has looked.
    `mailboxes_without_passwords` lists them; when a source cannot list mailboxes at all (Plesk to a
    subscription login) `unavailable` carries `site_migration:mailboxes: mailbox_passwords_required`,
    meaning *name each mailbox with its password*, not *mail cannot move*.

    ⛔ `POST` although it creates nothing: the body carries a live credential for somebody else's server.
    Name the organisation with `X-Zinn-Org` when you belong to more than one. Requires
    `hosting.import.manage`.
    ⛔ Answered `202` with a `pending` `probe_id` (since 2026-11-28): the sign-in runs on a worker, never
    in this request, because a slow host used to run past the API's 30 s worker limit and answer 500.
    The typed login is held in the secret store only until the probe ends. Poll the matching
    `probes/{probeId}` path: it answers the inventory when `status` is `done`, and a refusal as the same
    422 (with the same codes) this call used to return.

    Args:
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
            client=client,
            body=body,
        )
    ).parsed
