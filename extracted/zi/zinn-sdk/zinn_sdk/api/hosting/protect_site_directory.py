from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.protect_site_directory_body import ProtectSiteDirectoryBody
from ...models.site_protected_directory_created import SiteProtectedDirectoryCreated
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: ProtectSiteDirectoryBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/protection/directories".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteProtectedDirectoryCreated | None:
    if response.status_code == 201:
        response_201 = SiteProtectedDirectoryCreated.from_dict(response.json())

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
) -> Response[Error | SiteProtectedDirectoryCreated]:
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
    body: ProtectSiteDirectoryBody,
) -> Response[Error | SiteProtectedDirectoryCreated]:
    """Password-protect a folder on a site.

     Puts an HTTP password on one folder under the document root. `POST` and not a `PUT` of the whole set
    even though the vendor endpoint replaces it: the set is rebuilt by the engine from the entries the
    platform itself returned, precisely because we do not hold the other folders' passwords and must not
    ask a customer to re-enter them to protect a new one.

    ⛔ **The response carries a password, and it is the only one on this surface that does.** Omit
    `password` and the engine generates a strong one; either way the value is returned **exactly once**,
    written to no record of ours, and readable back by no endpoint. The whole response is therefore a
    credential: a client displays it once and does not cache it, store it in a query cache, put it in a
    URL, or include it in an error report. `username` may not contain a colon or a space — `:` separates
    the name from the hash in an `.htpasswd` file, so a name containing one produces a file that parses
    into something other than what was written.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProtectedDirectoryCreated]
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
    body: ProtectSiteDirectoryBody,
) -> Error | SiteProtectedDirectoryCreated | None:
    """Password-protect a folder on a site.

     Puts an HTTP password on one folder under the document root. `POST` and not a `PUT` of the whole set
    even though the vendor endpoint replaces it: the set is rebuilt by the engine from the entries the
    platform itself returned, precisely because we do not hold the other folders' passwords and must not
    ask a customer to re-enter them to protect a new one.

    ⛔ **The response carries a password, and it is the only one on this surface that does.** Omit
    `password` and the engine generates a strong one; either way the value is returned **exactly once**,
    written to no record of ours, and readable back by no endpoint. The whole response is therefore a
    credential: a client displays it once and does not cache it, store it in a query cache, put it in a
    URL, or include it in an error report. `username` may not contain a colon or a space — `:` separates
    the name from the hash in an `.htpasswd` file, so a name containing one produces a file that parses
    into something other than what was written.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProtectedDirectoryCreated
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
    body: ProtectSiteDirectoryBody,
) -> Response[Error | SiteProtectedDirectoryCreated]:
    """Password-protect a folder on a site.

     Puts an HTTP password on one folder under the document root. `POST` and not a `PUT` of the whole set
    even though the vendor endpoint replaces it: the set is rebuilt by the engine from the entries the
    platform itself returned, precisely because we do not hold the other folders' passwords and must not
    ask a customer to re-enter them to protect a new one.

    ⛔ **The response carries a password, and it is the only one on this surface that does.** Omit
    `password` and the engine generates a strong one; either way the value is returned **exactly once**,
    written to no record of ours, and readable back by no endpoint. The whole response is therefore a
    credential: a client displays it once and does not cache it, store it in a query cache, put it in a
    URL, or include it in an error report. `username` may not contain a colon or a space — `:` separates
    the name from the hash in an `.htpasswd` file, so a name containing one produces a file that parses
    into something other than what was written.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProtectedDirectoryCreated]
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
    body: ProtectSiteDirectoryBody,
) -> Error | SiteProtectedDirectoryCreated | None:
    """Password-protect a folder on a site.

     Puts an HTTP password on one folder under the document root. `POST` and not a `PUT` of the whole set
    even though the vendor endpoint replaces it: the set is rebuilt by the engine from the entries the
    platform itself returned, precisely because we do not hold the other folders' passwords and must not
    ask a customer to re-enter them to protect a new one.

    ⛔ **The response carries a password, and it is the only one on this surface that does.** Omit
    `password` and the engine generates a strong one; either way the value is returned **exactly once**,
    written to no record of ours, and readable back by no endpoint. The whole response is therefore a
    credential: a client displays it once and does not cache it, store it in a query cache, put it in a
    URL, or include it in an error report. `username` may not contain a colon or a space — `:` separates
    the name from the hash in an `.htpasswd` file, so a name containing one produces a file that parses
    into something other than what was written.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProtectedDirectoryCreated
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
