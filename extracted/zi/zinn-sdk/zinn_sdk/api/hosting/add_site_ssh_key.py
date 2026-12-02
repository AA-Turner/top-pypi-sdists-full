from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_site_ssh_key_request import AddSiteSshKeyRequest
from ...models.error import Error
from ...models.site_ssh_key import SiteSshKey
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AddSiteSshKeyRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ssh-keys".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSshKey | None:
    if response.status_code == 201:
        response_201 = SiteSshKey.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteSshKey]:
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
    body: AddSiteSshKeyRequest,
) -> Response[Error | SiteSshKey]:
    """Authorise a public key for SSH on a site.

     Files one public key under a handle and returns the key as it was stored. `201` and the created key
    rather than the whole list, because the list is re-read anyway: `can_create` is a property of the
    collection and the vendor's own key count moves with it.

    ⛔ **What makes a key valid is checked in the service, not in this schema**, and the sentence the
    customer reads is the same whichever door they came through — including the one that says *"that is
    your private key"*. A line that is not a public key we accept, a handle outside
    `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, a duplicate handle, or a package type that does not include SSH
    are all `422` with our wording, before the vendor is called. So is an account that is not paying yet
    (a trial or unpaid account, `refusal.ssh.paidOnly`; it unlocks by itself once the account pays).

    `404` for a site with no vendor hosting package, or one that is not the caller's. Requires
    `sites.view` **and** `sites.panel_access` — this write grants a shell.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteSshKeyRequest): ⛔ Shape only. What makes a public key valid is checked in the
            engine, deliberately: those rules are facts about what OpenSSH and the vendor accept, they
            must hold for a management command as well as for this endpoint, and the sentence a
            customer reads must be the same whichever door they came through — including the one that
            says *"that is your private key"*.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSshKey]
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
    body: AddSiteSshKeyRequest,
) -> Error | SiteSshKey | None:
    """Authorise a public key for SSH on a site.

     Files one public key under a handle and returns the key as it was stored. `201` and the created key
    rather than the whole list, because the list is re-read anyway: `can_create` is a property of the
    collection and the vendor's own key count moves with it.

    ⛔ **What makes a key valid is checked in the service, not in this schema**, and the sentence the
    customer reads is the same whichever door they came through — including the one that says *"that is
    your private key"*. A line that is not a public key we accept, a handle outside
    `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, a duplicate handle, or a package type that does not include SSH
    are all `422` with our wording, before the vendor is called. So is an account that is not paying yet
    (a trial or unpaid account, `refusal.ssh.paidOnly`; it unlocks by itself once the account pays).

    `404` for a site with no vendor hosting package, or one that is not the caller's. Requires
    `sites.view` **and** `sites.panel_access` — this write grants a shell.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteSshKeyRequest): ⛔ Shape only. What makes a public key valid is checked in the
            engine, deliberately: those rules are facts about what OpenSSH and the vendor accept, they
            must hold for a management command as well as for this endpoint, and the sentence a
            customer reads must be the same whichever door they came through — including the one that
            says *"that is your private key"*.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSshKey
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
    body: AddSiteSshKeyRequest,
) -> Response[Error | SiteSshKey]:
    """Authorise a public key for SSH on a site.

     Files one public key under a handle and returns the key as it was stored. `201` and the created key
    rather than the whole list, because the list is re-read anyway: `can_create` is a property of the
    collection and the vendor's own key count moves with it.

    ⛔ **What makes a key valid is checked in the service, not in this schema**, and the sentence the
    customer reads is the same whichever door they came through — including the one that says *"that is
    your private key"*. A line that is not a public key we accept, a handle outside
    `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, a duplicate handle, or a package type that does not include SSH
    are all `422` with our wording, before the vendor is called. So is an account that is not paying yet
    (a trial or unpaid account, `refusal.ssh.paidOnly`; it unlocks by itself once the account pays).

    `404` for a site with no vendor hosting package, or one that is not the caller's. Requires
    `sites.view` **and** `sites.panel_access` — this write grants a shell.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteSshKeyRequest): ⛔ Shape only. What makes a public key valid is checked in the
            engine, deliberately: those rules are facts about what OpenSSH and the vendor accept, they
            must hold for a management command as well as for this endpoint, and the sentence a
            customer reads must be the same whichever door they came through — including the one that
            says *"that is your private key"*.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSshKey]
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
    body: AddSiteSshKeyRequest,
) -> Error | SiteSshKey | None:
    """Authorise a public key for SSH on a site.

     Files one public key under a handle and returns the key as it was stored. `201` and the created key
    rather than the whole list, because the list is re-read anyway: `can_create` is a property of the
    collection and the vendor's own key count moves with it.

    ⛔ **What makes a key valid is checked in the service, not in this schema**, and the sentence the
    customer reads is the same whichever door they came through — including the one that says *"that is
    your private key"*. A line that is not a public key we accept, a handle outside
    `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`, a duplicate handle, or a package type that does not include SSH
    are all `422` with our wording, before the vendor is called. So is an account that is not paying yet
    (a trial or unpaid account, `refusal.ssh.paidOnly`; it unlocks by itself once the account pays).

    `404` for a site with no vendor hosting package, or one that is not the caller's. Requires
    `sites.view` **and** `sites.panel_access` — this write grants a shell.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddSiteSshKeyRequest): ⛔ Shape only. What makes a public key valid is checked in the
            engine, deliberately: those rules are facts about what OpenSSH and the vendor accept, they
            must hold for a management command as well as for this endpoint, and the sentence a
            customer reads must be the same whichever door they came through — including the one that
            says *"that is your private key"*.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSshKey
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
