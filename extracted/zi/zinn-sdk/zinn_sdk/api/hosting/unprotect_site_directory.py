from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_protection import SiteProtection
from ...models.unprotect_site_directory_body import UnprotectSiteDirectoryBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: UnprotectSiteDirectoryBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/protection/directories/remove".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteProtection | None:
    if response.status_code == 200:
        response_200 = SiteProtection.from_dict(response.json())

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
) -> Response[Error | SiteProtection]:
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
    body: UnprotectSiteDirectoryBody,
) -> Response[Error | SiteProtection]:
    """Take the password off a folder on a site.

     Removes the folder's HTTP password. Everything in it becomes publicly readable again the moment this
    returns, so the client names the folder back before calling.

    ⛔ A `POST` to a `/remove` sub-path rather than a `DELETE` with the folder in the URL, and the folder
    travels in the **body**: a directory contains slashes, and a percent-encoded `/` inside a path
    segment is rejected or silently decoded by enough proxies that it is not a contract worth betting a
    security control on.

    The whole protection state comes back, so the card re-renders from the server's answer. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UnprotectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProtection]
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
    body: UnprotectSiteDirectoryBody,
) -> Error | SiteProtection | None:
    """Take the password off a folder on a site.

     Removes the folder's HTTP password. Everything in it becomes publicly readable again the moment this
    returns, so the client names the folder back before calling.

    ⛔ A `POST` to a `/remove` sub-path rather than a `DELETE` with the folder in the URL, and the folder
    travels in the **body**: a directory contains slashes, and a percent-encoded `/` inside a path
    segment is rejected or silently decoded by enough proxies that it is not a contract worth betting a
    security control on.

    The whole protection state comes back, so the card re-renders from the server's answer. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UnprotectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProtection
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
    body: UnprotectSiteDirectoryBody,
) -> Response[Error | SiteProtection]:
    """Take the password off a folder on a site.

     Removes the folder's HTTP password. Everything in it becomes publicly readable again the moment this
    returns, so the client names the folder back before calling.

    ⛔ A `POST` to a `/remove` sub-path rather than a `DELETE` with the folder in the URL, and the folder
    travels in the **body**: a directory contains slashes, and a percent-encoded `/` inside a path
    segment is rejected or silently decoded by enough proxies that it is not a contract worth betting a
    security control on.

    The whole protection state comes back, so the card re-renders from the server's answer. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UnprotectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteProtection]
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
    body: UnprotectSiteDirectoryBody,
) -> Error | SiteProtection | None:
    """Take the password off a folder on a site.

     Removes the folder's HTTP password. Everything in it becomes publicly readable again the moment this
    returns, so the client names the folder back before calling.

    ⛔ A `POST` to a `/remove` sub-path rather than a `DELETE` with the folder in the URL, and the folder
    travels in the **body**: a directory contains slashes, and a percent-encoded `/` inside a path
    segment is rejected or silently decoded by enough proxies that it is not a contract worth betting a
    security control on.

    The whole protection state comes back, so the card re-renders from the server's answer. `404` for a
    site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UnprotectSiteDirectoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteProtection
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
