from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_collaborator import SiteCollaborator
from ...models.site_collaborator_create import SiteCollaboratorCreate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCollaboratorCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/collaborators".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCollaborator | None:
    if response.status_code == 201:
        response_201 = SiteCollaborator.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCollaborator]:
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
    body: SiteCollaboratorCreate,
) -> Response[Error | SiteCollaborator]:
    """Share this site with one person.

     Grants one person access to this one site at one role, optionally until a date. The narrowing is
    enforced by Postgres row-level security on the site table itself, not by a filter in a query, so it
    applies to every endpoint on this API rather than to the ones somebody remembered.

    ⛔ **Nobody is put into an organisation they did not agree to join.** Unless the address already
    belongs to a member of this site's organisation, it is invited in the same call — whether or not it
    has an account with us: an ordinary organisation invitation is sent at the `site_collaborator` role,
    the grant is returned with `status: pending` and a null `user_id`, and the organisation gains no
    membership for them until they accept. The answer has the same shape for an address with an account
    and one without, so this operation never discloses which is which. A person who is already a member
    at the `site_collaborator` role (they accepted before) is shared with directly and the grant is
    `active`. The moment they accept — which proves control of that inbox through the identity provider,
    so no id is ever guessed — the grant activates for that person. A pending grant narrows nobody:
    nothing is reachable until the accept. If the address already holds a pending invitation to the
    *whole* organisation the call is refused with `SITE_COLLABORATOR_ALREADY_INVITED` rather than
    quietly downgrading that invitation to one site.

    **What a collaborator may then do is the per-site role, on that site only.** A request whose path
    names a granted site is evaluated with the role's keys (`viewer` reads; `editor` adds
    `hosting.deploy.manage`, `sites.cache.purge`, `hosting.performance.manage`, `sites.wp_login`,
    `sites.panel_access`, `sites.restart`, `hosting.php.manage`; `manager` adds `hosting.backup.manage`,
    `hosting.ssl.manage`, `hosting.cdn.manage`, `hosting.applications.manage`, `hosting.import.manage`).
    A request naming any other site answers `404`, and a request naming no site — the collection
    endpoints and every organisation-level surface such as members, API keys and billing — carries only
    `sites.view`, so it is refused with `403`. Revoking a grant takes effect on the next request,
    whatever token the person is holding.

    Every refusal carries its OWN `error.code`, because the status says what happened and only the code
    says what to do about it. `409` is about the world: `SITE_COLLABORATOR_ALREADY_GRANTED` (this person
    already has a live or pending grant here), `SITE_COLLABORATOR_ALREADY_A_MEMBER` (they are already an
    unrestricted member, so a grant would imply a restriction we are not applying — a lie in an access
    table) and `SITE_COLLABORATOR_ALREADY_INVITED` (above). `422` is about the request:
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` and `SITE_COLLABORATOR_REASON_REQUIRED`.

    ⛔ Key on the code, never on `error.message`. The message is a sentence written for a person and it
    is translated; the code is the contract.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCollaborator]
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
    body: SiteCollaboratorCreate,
) -> Error | SiteCollaborator | None:
    """Share this site with one person.

     Grants one person access to this one site at one role, optionally until a date. The narrowing is
    enforced by Postgres row-level security on the site table itself, not by a filter in a query, so it
    applies to every endpoint on this API rather than to the ones somebody remembered.

    ⛔ **Nobody is put into an organisation they did not agree to join.** Unless the address already
    belongs to a member of this site's organisation, it is invited in the same call — whether or not it
    has an account with us: an ordinary organisation invitation is sent at the `site_collaborator` role,
    the grant is returned with `status: pending` and a null `user_id`, and the organisation gains no
    membership for them until they accept. The answer has the same shape for an address with an account
    and one without, so this operation never discloses which is which. A person who is already a member
    at the `site_collaborator` role (they accepted before) is shared with directly and the grant is
    `active`. The moment they accept — which proves control of that inbox through the identity provider,
    so no id is ever guessed — the grant activates for that person. A pending grant narrows nobody:
    nothing is reachable until the accept. If the address already holds a pending invitation to the
    *whole* organisation the call is refused with `SITE_COLLABORATOR_ALREADY_INVITED` rather than
    quietly downgrading that invitation to one site.

    **What a collaborator may then do is the per-site role, on that site only.** A request whose path
    names a granted site is evaluated with the role's keys (`viewer` reads; `editor` adds
    `hosting.deploy.manage`, `sites.cache.purge`, `hosting.performance.manage`, `sites.wp_login`,
    `sites.panel_access`, `sites.restart`, `hosting.php.manage`; `manager` adds `hosting.backup.manage`,
    `hosting.ssl.manage`, `hosting.cdn.manage`, `hosting.applications.manage`, `hosting.import.manage`).
    A request naming any other site answers `404`, and a request naming no site — the collection
    endpoints and every organisation-level surface such as members, API keys and billing — carries only
    `sites.view`, so it is refused with `403`. Revoking a grant takes effect on the next request,
    whatever token the person is holding.

    Every refusal carries its OWN `error.code`, because the status says what happened and only the code
    says what to do about it. `409` is about the world: `SITE_COLLABORATOR_ALREADY_GRANTED` (this person
    already has a live or pending grant here), `SITE_COLLABORATOR_ALREADY_A_MEMBER` (they are already an
    unrestricted member, so a grant would imply a restriction we are not applying — a lie in an access
    table) and `SITE_COLLABORATOR_ALREADY_INVITED` (above). `422` is about the request:
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` and `SITE_COLLABORATOR_REASON_REQUIRED`.

    ⛔ Key on the code, never on `error.message`. The message is a sentence written for a person and it
    is translated; the code is the contract.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCollaborator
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
    body: SiteCollaboratorCreate,
) -> Response[Error | SiteCollaborator]:
    """Share this site with one person.

     Grants one person access to this one site at one role, optionally until a date. The narrowing is
    enforced by Postgres row-level security on the site table itself, not by a filter in a query, so it
    applies to every endpoint on this API rather than to the ones somebody remembered.

    ⛔ **Nobody is put into an organisation they did not agree to join.** Unless the address already
    belongs to a member of this site's organisation, it is invited in the same call — whether or not it
    has an account with us: an ordinary organisation invitation is sent at the `site_collaborator` role,
    the grant is returned with `status: pending` and a null `user_id`, and the organisation gains no
    membership for them until they accept. The answer has the same shape for an address with an account
    and one without, so this operation never discloses which is which. A person who is already a member
    at the `site_collaborator` role (they accepted before) is shared with directly and the grant is
    `active`. The moment they accept — which proves control of that inbox through the identity provider,
    so no id is ever guessed — the grant activates for that person. A pending grant narrows nobody:
    nothing is reachable until the accept. If the address already holds a pending invitation to the
    *whole* organisation the call is refused with `SITE_COLLABORATOR_ALREADY_INVITED` rather than
    quietly downgrading that invitation to one site.

    **What a collaborator may then do is the per-site role, on that site only.** A request whose path
    names a granted site is evaluated with the role's keys (`viewer` reads; `editor` adds
    `hosting.deploy.manage`, `sites.cache.purge`, `hosting.performance.manage`, `sites.wp_login`,
    `sites.panel_access`, `sites.restart`, `hosting.php.manage`; `manager` adds `hosting.backup.manage`,
    `hosting.ssl.manage`, `hosting.cdn.manage`, `hosting.applications.manage`, `hosting.import.manage`).
    A request naming any other site answers `404`, and a request naming no site — the collection
    endpoints and every organisation-level surface such as members, API keys and billing — carries only
    `sites.view`, so it is refused with `403`. Revoking a grant takes effect on the next request,
    whatever token the person is holding.

    Every refusal carries its OWN `error.code`, because the status says what happened and only the code
    says what to do about it. `409` is about the world: `SITE_COLLABORATOR_ALREADY_GRANTED` (this person
    already has a live or pending grant here), `SITE_COLLABORATOR_ALREADY_A_MEMBER` (they are already an
    unrestricted member, so a grant would imply a restriction we are not applying — a lie in an access
    table) and `SITE_COLLABORATOR_ALREADY_INVITED` (above). `422` is about the request:
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` and `SITE_COLLABORATOR_REASON_REQUIRED`.

    ⛔ Key on the code, never on `error.message`. The message is a sentence written for a person and it
    is translated; the code is the contract.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCollaborator]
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
    body: SiteCollaboratorCreate,
) -> Error | SiteCollaborator | None:
    """Share this site with one person.

     Grants one person access to this one site at one role, optionally until a date. The narrowing is
    enforced by Postgres row-level security on the site table itself, not by a filter in a query, so it
    applies to every endpoint on this API rather than to the ones somebody remembered.

    ⛔ **Nobody is put into an organisation they did not agree to join.** Unless the address already
    belongs to a member of this site's organisation, it is invited in the same call — whether or not it
    has an account with us: an ordinary organisation invitation is sent at the `site_collaborator` role,
    the grant is returned with `status: pending` and a null `user_id`, and the organisation gains no
    membership for them until they accept. The answer has the same shape for an address with an account
    and one without, so this operation never discloses which is which. A person who is already a member
    at the `site_collaborator` role (they accepted before) is shared with directly and the grant is
    `active`. The moment they accept — which proves control of that inbox through the identity provider,
    so no id is ever guessed — the grant activates for that person. A pending grant narrows nobody:
    nothing is reachable until the accept. If the address already holds a pending invitation to the
    *whole* organisation the call is refused with `SITE_COLLABORATOR_ALREADY_INVITED` rather than
    quietly downgrading that invitation to one site.

    **What a collaborator may then do is the per-site role, on that site only.** A request whose path
    names a granted site is evaluated with the role's keys (`viewer` reads; `editor` adds
    `hosting.deploy.manage`, `sites.cache.purge`, `hosting.performance.manage`, `sites.wp_login`,
    `sites.panel_access`, `sites.restart`, `hosting.php.manage`; `manager` adds `hosting.backup.manage`,
    `hosting.ssl.manage`, `hosting.cdn.manage`, `hosting.applications.manage`, `hosting.import.manage`).
    A request naming any other site answers `404`, and a request naming no site — the collection
    endpoints and every organisation-level surface such as members, API keys and billing — carries only
    `sites.view`, so it is refused with `403`. Revoking a grant takes effect on the next request,
    whatever token the person is holding.

    Every refusal carries its OWN `error.code`, because the status says what happened and only the code
    says what to do about it. `409` is about the world: `SITE_COLLABORATOR_ALREADY_GRANTED` (this person
    already has a live or pending grant here), `SITE_COLLABORATOR_ALREADY_A_MEMBER` (they are already an
    unrestricted member, so a grant would imply a restriction we are not applying — a lie in an access
    table) and `SITE_COLLABORATOR_ALREADY_INVITED` (above). `422` is about the request:
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` and `SITE_COLLABORATOR_REASON_REQUIRED`.

    ⛔ Key on the code, never on `error.message`. The message is a sentence written for a person and it
    is translated; the code is the contract.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCollaborator
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
