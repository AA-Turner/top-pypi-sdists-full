from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_discovery_request import MigrationDiscoveryRequest
from ...models.migration_discovery_result import MigrationDiscoveryResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: MigrationDiscoveryRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/migrations/discover".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationDiscoveryResult | None:
    if response.status_code == 202:
        response_202 = MigrationDiscoveryResult.from_dict(response.json())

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
) -> Response[Error | MigrationDiscoveryResult]:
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
    body: MigrationDiscoveryRequest,
) -> Response[Error | MigrationDiscoveryResult]:
    """Work out which control panel a host runs, from the hostname alone.

     Takes a hostname and **no credential**, and answers which control panel the host is running, on
    which port, and what we would expect to be able to take off it. It exists because the step before it
    used to be a dropdown asking a prospect to choose "cPanel / WHM" or "DirectAdmin" and to know their
    own control-panel port — which the customer who is leaving a host they are unhappy with frequently
    cannot answer, and a form that cannot be filled in is a migration that is postponed for ever.

    It runs unauthenticated TCP connects and reads public sign-in pages. Five protocol fingerprints
    decide first (`cpsrvd` in a `Server:` header, `PLESKSESSID`, and so on — facts about software, not a
    list of hosting brands that would rot); a language model is asked to read the page **only** when
    that table is not confident, and its answer is weighted evidence that cannot outrank a protocol
    banner. `agent_used` says whether it was asked.

    `outcome` is three-valued and never a boolean: `identified`, `unidentified` (something answered and
    we cannot place it — a candidate for the managed migration) and `unreachable` (nothing answered at
    all — usually a typo or a firewall). Those have opposite remedies, so folding them would hand both
    populations the same wrong advice.

    `routes` lists every way in that was tried and whether it answered, with `checked` distinguishing
    "closed" from "we never got to try". Read it when a panel is firewalled: a host with 2083 closed and
    22 open can still have its files, databases and mail moved. **Nothing we do installs anything on the
    source** — no migration plugin, no backup plugin, no agent — so a host that forbids those blocks
    none of it.

    ⛔ `POST` although it creates nothing and carries no secret: it knocks on a third party's
    administrative ports, which is an act rather than a lookup, and must not be repeated by a prefetch
    or a back button. A bad hostname or a dead host is an `outcome`, not an error. Requires
    `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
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
    body: MigrationDiscoveryRequest,
) -> Error | MigrationDiscoveryResult | None:
    """Work out which control panel a host runs, from the hostname alone.

     Takes a hostname and **no credential**, and answers which control panel the host is running, on
    which port, and what we would expect to be able to take off it. It exists because the step before it
    used to be a dropdown asking a prospect to choose "cPanel / WHM" or "DirectAdmin" and to know their
    own control-panel port — which the customer who is leaving a host they are unhappy with frequently
    cannot answer, and a form that cannot be filled in is a migration that is postponed for ever.

    It runs unauthenticated TCP connects and reads public sign-in pages. Five protocol fingerprints
    decide first (`cpsrvd` in a `Server:` header, `PLESKSESSID`, and so on — facts about software, not a
    list of hosting brands that would rot); a language model is asked to read the page **only** when
    that table is not confident, and its answer is weighted evidence that cannot outrank a protocol
    banner. `agent_used` says whether it was asked.

    `outcome` is three-valued and never a boolean: `identified`, `unidentified` (something answered and
    we cannot place it — a candidate for the managed migration) and `unreachable` (nothing answered at
    all — usually a typo or a firewall). Those have opposite remedies, so folding them would hand both
    populations the same wrong advice.

    `routes` lists every way in that was tried and whether it answered, with `checked` distinguishing
    "closed" from "we never got to try". Read it when a panel is firewalled: a host with 2083 closed and
    22 open can still have its files, databases and mail moved. **Nothing we do installs anything on the
    source** — no migration plugin, no backup plugin, no agent — so a host that forbids those blocks
    none of it.

    ⛔ `POST` although it creates nothing and carries no secret: it knocks on a third party's
    administrative ports, which is an act rather than a lookup, and must not be repeated by a prefetch
    or a back button. A bad hostname or a dead host is an `outcome`, not an error. Requires
    `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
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
    body: MigrationDiscoveryRequest,
) -> Response[Error | MigrationDiscoveryResult]:
    """Work out which control panel a host runs, from the hostname alone.

     Takes a hostname and **no credential**, and answers which control panel the host is running, on
    which port, and what we would expect to be able to take off it. It exists because the step before it
    used to be a dropdown asking a prospect to choose "cPanel / WHM" or "DirectAdmin" and to know their
    own control-panel port — which the customer who is leaving a host they are unhappy with frequently
    cannot answer, and a form that cannot be filled in is a migration that is postponed for ever.

    It runs unauthenticated TCP connects and reads public sign-in pages. Five protocol fingerprints
    decide first (`cpsrvd` in a `Server:` header, `PLESKSESSID`, and so on — facts about software, not a
    list of hosting brands that would rot); a language model is asked to read the page **only** when
    that table is not confident, and its answer is weighted evidence that cannot outrank a protocol
    banner. `agent_used` says whether it was asked.

    `outcome` is three-valued and never a boolean: `identified`, `unidentified` (something answered and
    we cannot place it — a candidate for the managed migration) and `unreachable` (nothing answered at
    all — usually a typo or a firewall). Those have opposite remedies, so folding them would hand both
    populations the same wrong advice.

    `routes` lists every way in that was tried and whether it answered, with `checked` distinguishing
    "closed" from "we never got to try". Read it when a panel is firewalled: a host with 2083 closed and
    22 open can still have its files, databases and mail moved. **Nothing we do installs anything on the
    source** — no migration plugin, no backup plugin, no agent — so a host that forbids those blocks
    none of it.

    ⛔ `POST` although it creates nothing and carries no secret: it knocks on a third party's
    administrative ports, which is an act rather than a lookup, and must not be repeated by a prefetch
    or a back button. A bad hostname or a dead host is an `outcome`, not an error. Requires
    `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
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
    body: MigrationDiscoveryRequest,
) -> Error | MigrationDiscoveryResult | None:
    """Work out which control panel a host runs, from the hostname alone.

     Takes a hostname and **no credential**, and answers which control panel the host is running, on
    which port, and what we would expect to be able to take off it. It exists because the step before it
    used to be a dropdown asking a prospect to choose "cPanel / WHM" or "DirectAdmin" and to know their
    own control-panel port — which the customer who is leaving a host they are unhappy with frequently
    cannot answer, and a form that cannot be filled in is a migration that is postponed for ever.

    It runs unauthenticated TCP connects and reads public sign-in pages. Five protocol fingerprints
    decide first (`cpsrvd` in a `Server:` header, `PLESKSESSID`, and so on — facts about software, not a
    list of hosting brands that would rot); a language model is asked to read the page **only** when
    that table is not confident, and its answer is weighted evidence that cannot outrank a protocol
    banner. `agent_used` says whether it was asked.

    `outcome` is three-valued and never a boolean: `identified`, `unidentified` (something answered and
    we cannot place it — a candidate for the managed migration) and `unreachable` (nothing answered at
    all — usually a typo or a firewall). Those have opposite remedies, so folding them would hand both
    populations the same wrong advice.

    `routes` lists every way in that was tried and whether it answered, with `checked` distinguishing
    "closed" from "we never got to try". Read it when a panel is firewalled: a host with 2083 closed and
    22 open can still have its files, databases and mail moved. **Nothing we do installs anything on the
    source** — no migration plugin, no backup plugin, no agent — so a host that forbids those blocks
    none of it.

    ⛔ `POST` although it creates nothing and carries no secret: it knocks on a third party's
    administrative ports, which is an act rather than a lookup, and must not be repeated by a prefetch
    or a back button. A bad hostname or a dead host is an `outcome`, not an error. Requires
    `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationDiscoveryRequest): ⛔ A hostname, and deliberately **nothing else**. The
            whole value of this step is that it runs before a password exists — a prospect can be told
            what they are on, and what we will be able to take, without having trusted us with
            anything. A credential field here would put a third party's login on the wire for a
            request that cannot use it.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
