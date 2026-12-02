from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deploy_and_migrate import DeployAndMigrate
from ...models.error import Error
from ...models.org_migration import OrgMigration
from ...types import Response


def _get_kwargs(
    *,
    body: DeployAndMigrate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrgMigration | None:
    if response.status_code == 202:
        response_202 = OrgMigration.from_dict(response.json())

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
) -> Response[Error | OrgMigration]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployAndMigrate,
) -> Response[Error | OrgMigration]:
    """Create the site and start migrating onto it, in one call.

     The *"deploy it and start the migration straight away"* path, and the only one that works from an
    account with **no sites yet**.

    ⛔⛔ One endpoint rather than "call `POST /v1/sites` then `POST /v1/sites/{id}/migrations`", because
    the two-call version fails badly: a browser closed between them, or a migration refused for a bad
    password, leaves an **orphan site** the customer never asked for, holding one of their plan's site
    slots, with a hostname they must now delete. Each endpoint did exactly what it was asked and the
    customer is left holding it.

    So the ordering here is load-bearing: the source is probed **first**, and the site is created only
    once the credentials have been proven against the customer's old host and the estate enumerated. The
    two failures a customer will actually hit both happen while nothing has been created — and so do the
    attestation and mail refusals (`ownership_not_attested`, `mailbox_passwords_required`,
    `source_cannot_migrate_mail`), which until 2026-09-13 were asked only after the site existed. Send
    `mailbox_passwords` for the addresses `POST /v1/migrations/probe` lists.

    ⛔ Not idempotent, and it does not pretend to be — a retry is refused by the hostname uniqueness
    constraint, which is a clean conflict rather than a second site.

    Requires **both** `sites.create` and `hosting.import.manage`: it spends a site slot *and* connects
    to a third party's production server, and a principal holding one of those powers must not acquire
    the other by coming through this door.

    ⚖️ **A full plan does not refuse a migration** (row 1107#13, owner 2026-11-07: *"better that than
    refusing the migration in"*). With no free site slot the site is still created and migrated, then
    **frozen** (served, but read-only, no cron, no mail) with the `site_slots_frozen` notice; an upgrade
    or a deleted site unfreezes it within about ten minutes. The oldest such sites get any free room
    first. The slot refusal stands only past the hard cap of `max(10 × the plan's sites, sites + 9)`,
    and an organization with no plan on the line is still refused.

    Args:
        body (DeployAndMigrate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMigration]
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
    body: DeployAndMigrate,
) -> Error | OrgMigration | None:
    """Create the site and start migrating onto it, in one call.

     The *"deploy it and start the migration straight away"* path, and the only one that works from an
    account with **no sites yet**.

    ⛔⛔ One endpoint rather than "call `POST /v1/sites` then `POST /v1/sites/{id}/migrations`", because
    the two-call version fails badly: a browser closed between them, or a migration refused for a bad
    password, leaves an **orphan site** the customer never asked for, holding one of their plan's site
    slots, with a hostname they must now delete. Each endpoint did exactly what it was asked and the
    customer is left holding it.

    So the ordering here is load-bearing: the source is probed **first**, and the site is created only
    once the credentials have been proven against the customer's old host and the estate enumerated. The
    two failures a customer will actually hit both happen while nothing has been created — and so do the
    attestation and mail refusals (`ownership_not_attested`, `mailbox_passwords_required`,
    `source_cannot_migrate_mail`), which until 2026-09-13 were asked only after the site existed. Send
    `mailbox_passwords` for the addresses `POST /v1/migrations/probe` lists.

    ⛔ Not idempotent, and it does not pretend to be — a retry is refused by the hostname uniqueness
    constraint, which is a clean conflict rather than a second site.

    Requires **both** `sites.create` and `hosting.import.manage`: it spends a site slot *and* connects
    to a third party's production server, and a principal holding one of those powers must not acquire
    the other by coming through this door.

    ⚖️ **A full plan does not refuse a migration** (row 1107#13, owner 2026-11-07: *"better that than
    refusing the migration in"*). With no free site slot the site is still created and migrated, then
    **frozen** (served, but read-only, no cron, no mail) with the `site_slots_frozen` notice; an upgrade
    or a deleted site unfreezes it within about ten minutes. The oldest such sites get any free room
    first. The slot refusal stands only past the hard cap of `max(10 × the plan's sites, sites + 9)`,
    and an organization with no plan on the line is still refused.

    Args:
        body (DeployAndMigrate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMigration
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DeployAndMigrate,
) -> Response[Error | OrgMigration]:
    """Create the site and start migrating onto it, in one call.

     The *"deploy it and start the migration straight away"* path, and the only one that works from an
    account with **no sites yet**.

    ⛔⛔ One endpoint rather than "call `POST /v1/sites` then `POST /v1/sites/{id}/migrations`", because
    the two-call version fails badly: a browser closed between them, or a migration refused for a bad
    password, leaves an **orphan site** the customer never asked for, holding one of their plan's site
    slots, with a hostname they must now delete. Each endpoint did exactly what it was asked and the
    customer is left holding it.

    So the ordering here is load-bearing: the source is probed **first**, and the site is created only
    once the credentials have been proven against the customer's old host and the estate enumerated. The
    two failures a customer will actually hit both happen while nothing has been created — and so do the
    attestation and mail refusals (`ownership_not_attested`, `mailbox_passwords_required`,
    `source_cannot_migrate_mail`), which until 2026-09-13 were asked only after the site existed. Send
    `mailbox_passwords` for the addresses `POST /v1/migrations/probe` lists.

    ⛔ Not idempotent, and it does not pretend to be — a retry is refused by the hostname uniqueness
    constraint, which is a clean conflict rather than a second site.

    Requires **both** `sites.create` and `hosting.import.manage`: it spends a site slot *and* connects
    to a third party's production server, and a principal holding one of those powers must not acquire
    the other by coming through this door.

    ⚖️ **A full plan does not refuse a migration** (row 1107#13, owner 2026-11-07: *"better that than
    refusing the migration in"*). With no free site slot the site is still created and migrated, then
    **frozen** (served, but read-only, no cron, no mail) with the `site_slots_frozen` notice; an upgrade
    or a deleted site unfreezes it within about ten minutes. The oldest such sites get any free room
    first. The slot refusal stands only past the hard cap of `max(10 × the plan's sites, sites + 9)`,
    and an organization with no plan on the line is still refused.

    Args:
        body (DeployAndMigrate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMigration]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DeployAndMigrate,
) -> Error | OrgMigration | None:
    """Create the site and start migrating onto it, in one call.

     The *"deploy it and start the migration straight away"* path, and the only one that works from an
    account with **no sites yet**.

    ⛔⛔ One endpoint rather than "call `POST /v1/sites` then `POST /v1/sites/{id}/migrations`", because
    the two-call version fails badly: a browser closed between them, or a migration refused for a bad
    password, leaves an **orphan site** the customer never asked for, holding one of their plan's site
    slots, with a hostname they must now delete. Each endpoint did exactly what it was asked and the
    customer is left holding it.

    So the ordering here is load-bearing: the source is probed **first**, and the site is created only
    once the credentials have been proven against the customer's old host and the estate enumerated. The
    two failures a customer will actually hit both happen while nothing has been created — and so do the
    attestation and mail refusals (`ownership_not_attested`, `mailbox_passwords_required`,
    `source_cannot_migrate_mail`), which until 2026-09-13 were asked only after the site existed. Send
    `mailbox_passwords` for the addresses `POST /v1/migrations/probe` lists.

    ⛔ Not idempotent, and it does not pretend to be — a retry is refused by the hostname uniqueness
    constraint, which is a clean conflict rather than a second site.

    Requires **both** `sites.create` and `hosting.import.manage`: it spends a site slot *and* connects
    to a third party's production server, and a principal holding one of those powers must not acquire
    the other by coming through this door.

    ⚖️ **A full plan does not refuse a migration** (row 1107#13, owner 2026-11-07: *"better that than
    refusing the migration in"*). With no free site slot the site is still created and migrated, then
    **frozen** (served, but read-only, no cron, no mail) with the `site_slots_frozen` notice; an upgrade
    or a deleted site unfreezes it within about ten minutes. The oldest such sites get any free room
    first. The slot refusal stands only past the hard cap of `max(10 × the plan's sites, sites + 9)`,
    and an organization with no plan on the line is still refused.

    Args:
        body (DeployAndMigrate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMigration
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
