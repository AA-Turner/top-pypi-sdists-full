from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delegated_access_set import DelegatedAccessSet
from ...models.delegated_person import DelegatedPerson
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: DelegatedAccessSet,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/orgs/{org_id}/delegated-access".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DelegatedPerson | Error | None:
    if response.status_code == 200:
        response_200 = DelegatedPerson.from_dict(response.json())

        return response_200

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
) -> Response[DelegatedPerson | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DelegatedAccessSet,
) -> Response[DelegatedPerson | Error]:
    """Set exactly which sites one person holds, and the role on each.

     One call for every change to one person: invite them, add a site, change a role, remove a site.
    After it the person holds EXACTLY the sites in `sites`. Sites they already hold keep their grant and
    have the role (and, when `expires_at` is sent, the end date) updated in place; new sites are granted
    to somebody already in this organisation, and for anybody else — with an account or without —
    invited, with one invitation however many sites and no membership until they accept (the answer does
    not disclose whether the address has an account); sites left out are revoked. The whole call is
    atomic: one refused site leaves every other site as it was.

    The same rules as sharing one site (`shareSiteWithCollaborator`) apply, with the same codes:
    `SITE_COLLABORATOR_ALREADY_A_MEMBER` (409), `SITE_COLLABORATOR_ALREADY_INVITED` (409),
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` (422) and `SITE_COLLABORATOR_REASON_REQUIRED` (422 — a new
    site for somebody with no reason on record). Two are this endpoint's own:
    `SITE_COLLABORATOR_SITE_NOT_IN_ORG` (422 — one code for "no such site" and "a site of another
    organisation", so it is not an oracle) and `SITE_COLLABORATOR_DUPLICATE_SITE` (422).

    Saving a person whose invitation has lapsed sends it again; saving one whose invitation is still
    live does not. To remove every site, use the revoke endpoint — an empty `sites` is refused, so an
    accidental untick of the last box is never a revoke.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegatedPerson | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DelegatedAccessSet,
) -> DelegatedPerson | Error | None:
    """Set exactly which sites one person holds, and the role on each.

     One call for every change to one person: invite them, add a site, change a role, remove a site.
    After it the person holds EXACTLY the sites in `sites`. Sites they already hold keep their grant and
    have the role (and, when `expires_at` is sent, the end date) updated in place; new sites are granted
    to somebody already in this organisation, and for anybody else — with an account or without —
    invited, with one invitation however many sites and no membership until they accept (the answer does
    not disclose whether the address has an account); sites left out are revoked. The whole call is
    atomic: one refused site leaves every other site as it was.

    The same rules as sharing one site (`shareSiteWithCollaborator`) apply, with the same codes:
    `SITE_COLLABORATOR_ALREADY_A_MEMBER` (409), `SITE_COLLABORATOR_ALREADY_INVITED` (409),
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` (422) and `SITE_COLLABORATOR_REASON_REQUIRED` (422 — a new
    site for somebody with no reason on record). Two are this endpoint's own:
    `SITE_COLLABORATOR_SITE_NOT_IN_ORG` (422 — one code for "no such site" and "a site of another
    organisation", so it is not an oracle) and `SITE_COLLABORATOR_DUPLICATE_SITE` (422).

    Saving a person whose invitation has lapsed sends it again; saving one whose invitation is still
    live does not. To remove every site, use the revoke endpoint — an empty `sites` is refused, so an
    accidental untick of the last box is never a revoke.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegatedPerson | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DelegatedAccessSet,
) -> Response[DelegatedPerson | Error]:
    """Set exactly which sites one person holds, and the role on each.

     One call for every change to one person: invite them, add a site, change a role, remove a site.
    After it the person holds EXACTLY the sites in `sites`. Sites they already hold keep their grant and
    have the role (and, when `expires_at` is sent, the end date) updated in place; new sites are granted
    to somebody already in this organisation, and for anybody else — with an account or without —
    invited, with one invitation however many sites and no membership until they accept (the answer does
    not disclose whether the address has an account); sites left out are revoked. The whole call is
    atomic: one refused site leaves every other site as it was.

    The same rules as sharing one site (`shareSiteWithCollaborator`) apply, with the same codes:
    `SITE_COLLABORATOR_ALREADY_A_MEMBER` (409), `SITE_COLLABORATOR_ALREADY_INVITED` (409),
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` (422) and `SITE_COLLABORATOR_REASON_REQUIRED` (422 — a new
    site for somebody with no reason on record). Two are this endpoint's own:
    `SITE_COLLABORATOR_SITE_NOT_IN_ORG` (422 — one code for "no such site" and "a site of another
    organisation", so it is not an oracle) and `SITE_COLLABORATOR_DUPLICATE_SITE` (422).

    Saving a person whose invitation has lapsed sends it again; saving one whose invitation is still
    live does not. To remove every site, use the revoke endpoint — an empty `sites` is refused, so an
    accidental untick of the last box is never a revoke.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DelegatedPerson | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DelegatedAccessSet,
) -> DelegatedPerson | Error | None:
    """Set exactly which sites one person holds, and the role on each.

     One call for every change to one person: invite them, add a site, change a role, remove a site.
    After it the person holds EXACTLY the sites in `sites`. Sites they already hold keep their grant and
    have the role (and, when `expires_at` is sent, the end date) updated in place; new sites are granted
    to somebody already in this organisation, and for anybody else — with an account or without —
    invited, with one invitation however many sites and no membership until they accept (the answer does
    not disclose whether the address has an account); sites left out are revoked. The whole call is
    atomic: one refused site leaves every other site as it was.

    The same rules as sharing one site (`shareSiteWithCollaborator`) apply, with the same codes:
    `SITE_COLLABORATOR_ALREADY_A_MEMBER` (409), `SITE_COLLABORATOR_ALREADY_INVITED` (409),
    `SITE_COLLABORATOR_EXPIRY_IN_THE_PAST` (422) and `SITE_COLLABORATOR_REASON_REQUIRED` (422 — a new
    site for somebody with no reason on record). Two are this endpoint's own:
    `SITE_COLLABORATOR_SITE_NOT_IN_ORG` (422 — one code for "no such site" and "a site of another
    organisation", so it is not an oracle) and `SITE_COLLABORATOR_DUPLICATE_SITE` (422).

    Saving a person whose invitation has lapsed sends it again; saving one whose invitation is still
    live does not. To remove every site, use the revoke endpoint — an empty `sites` is refused, so an
    accidental untick of the last box is never a revoke.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DelegatedAccessSet):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DelegatedPerson | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
