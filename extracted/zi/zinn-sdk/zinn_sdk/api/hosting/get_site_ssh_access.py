from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ssh_access import SiteSshAccess
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ssh-keys".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSshAccess | None:
    if response.status_code == 200:
        response_200 = SiteSshAccess.from_dict(response.json())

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
) -> Response[Error | SiteSshAccess]:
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
) -> Response[Error | SiteSshAccess]:
    """List a site's authorised SSH keys.

     Every public key that can open a shell on the site's hosting package, together with whether the
    package restricts SSH to a list of addresses. `ssh` has been rendered as an included plan feature
    since the Hosting tab shipped — from a vendor flag that really is `true` on both package types we
    sell — with no way anywhere in the product to upload a key, so until this resource existed the
    entitlement was sold and read by nothing.

    ⛔ `ip_restricted` is its own field and must never be derived from `ip_allowlist == []`. The vendor
    answers "no restriction" as null, and an empty list rendered as a restriction would tell the
    customer they are protected when the truth is the opposite. `ip_allowlist_editable` is false today
    for a **vendor** reason rather than a plan one, so a client renders the list read-only instead of an
    editor that cannot save.

    A site that is not on a vendor hosting package has no such resource and returns `404`, exactly as an
    out-of-scope or unknown id does — never a `403`, never an existence oracle. Requires `sites.view`
    **and** `sites.panel_access`: the list is the access-control state of a shell on the customer's
    server, which is strictly more than the phpMyAdmin and file-manager access that key already names.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSshAccess]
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
) -> Error | SiteSshAccess | None:
    """List a site's authorised SSH keys.

     Every public key that can open a shell on the site's hosting package, together with whether the
    package restricts SSH to a list of addresses. `ssh` has been rendered as an included plan feature
    since the Hosting tab shipped — from a vendor flag that really is `true` on both package types we
    sell — with no way anywhere in the product to upload a key, so until this resource existed the
    entitlement was sold and read by nothing.

    ⛔ `ip_restricted` is its own field and must never be derived from `ip_allowlist == []`. The vendor
    answers "no restriction" as null, and an empty list rendered as a restriction would tell the
    customer they are protected when the truth is the opposite. `ip_allowlist_editable` is false today
    for a **vendor** reason rather than a plan one, so a client renders the list read-only instead of an
    editor that cannot save.

    A site that is not on a vendor hosting package has no such resource and returns `404`, exactly as an
    out-of-scope or unknown id does — never a `403`, never an existence oracle. Requires `sites.view`
    **and** `sites.panel_access`: the list is the access-control state of a shell on the customer's
    server, which is strictly more than the phpMyAdmin and file-manager access that key already names.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSshAccess
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSshAccess]:
    """List a site's authorised SSH keys.

     Every public key that can open a shell on the site's hosting package, together with whether the
    package restricts SSH to a list of addresses. `ssh` has been rendered as an included plan feature
    since the Hosting tab shipped — from a vendor flag that really is `true` on both package types we
    sell — with no way anywhere in the product to upload a key, so until this resource existed the
    entitlement was sold and read by nothing.

    ⛔ `ip_restricted` is its own field and must never be derived from `ip_allowlist == []`. The vendor
    answers "no restriction" as null, and an empty list rendered as a restriction would tell the
    customer they are protected when the truth is the opposite. `ip_allowlist_editable` is false today
    for a **vendor** reason rather than a plan one, so a client renders the list read-only instead of an
    editor that cannot save.

    A site that is not on a vendor hosting package has no such resource and returns `404`, exactly as an
    out-of-scope or unknown id does — never a `403`, never an existence oracle. Requires `sites.view`
    **and** `sites.panel_access`: the list is the access-control state of a shell on the customer's
    server, which is strictly more than the phpMyAdmin and file-manager access that key already names.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSshAccess]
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
) -> Error | SiteSshAccess | None:
    """List a site's authorised SSH keys.

     Every public key that can open a shell on the site's hosting package, together with whether the
    package restricts SSH to a list of addresses. `ssh` has been rendered as an included plan feature
    since the Hosting tab shipped — from a vendor flag that really is `true` on both package types we
    sell — with no way anywhere in the product to upload a key, so until this resource existed the
    entitlement was sold and read by nothing.

    ⛔ `ip_restricted` is its own field and must never be derived from `ip_allowlist == []`. The vendor
    answers "no restriction" as null, and an empty list rendered as a restriction would tell the
    customer they are protected when the truth is the opposite. `ip_allowlist_editable` is false today
    for a **vendor** reason rather than a plan one, so a client renders the list read-only instead of an
    editor that cannot save.

    A site that is not on a vendor hosting package has no such resource and returns `404`, exactly as an
    out-of-scope or unknown id does — never a `403`, never an existence oracle. Requires `sites.view`
    **and** `sites.panel_access`: the list is the access-control state of a shell on the customer's
    server, which is strictly more than the phpMyAdmin and file-manager access that key already names.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSshAccess
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
