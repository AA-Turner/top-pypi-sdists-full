from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_node_version import SiteNodeVersion
from ...models.site_node_version_update import SiteNodeVersionUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteNodeVersionUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/node-version".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteNodeVersion | None:
    if response.status_code == 202:
        response_202 = SiteNodeVersion.from_dict(response.json())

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
) -> Response[Error | SiteNodeVersion]:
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
    body: SiteNodeVersionUpdate,
) -> Response[Error | SiteNodeVersion]:
    """Switch a Node site's Node.js version.

     Sets a plain Node site's Node.js major and returns `202 Accepted`. The target must be an offered
    major (or the site's own current one); anything else is a `422`. Requires `hosting.php.manage`, the
    runtime-version key the PHP switch uses: the same roles hold it and it is the same kind of change
    (which runtime serves the site).

    **The machine serving the site is told before the row is written** (`cloudlinux-selector` for the
    Node.js selector, then a read-back). A major the machine refuses is a `422` and the row is left
    alone. A machine that cannot be reached is a `503` and nothing changes anywhere. A site with no
    machine yet records the major as desired state (`applied: false`) and provisioning applies it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteNodeVersionUpdate): The Node.js major to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteNodeVersion]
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
    body: SiteNodeVersionUpdate,
) -> Error | SiteNodeVersion | None:
    """Switch a Node site's Node.js version.

     Sets a plain Node site's Node.js major and returns `202 Accepted`. The target must be an offered
    major (or the site's own current one); anything else is a `422`. Requires `hosting.php.manage`, the
    runtime-version key the PHP switch uses: the same roles hold it and it is the same kind of change
    (which runtime serves the site).

    **The machine serving the site is told before the row is written** (`cloudlinux-selector` for the
    Node.js selector, then a read-back). A major the machine refuses is a `422` and the row is left
    alone. A machine that cannot be reached is a `503` and nothing changes anywhere. A site with no
    machine yet records the major as desired state (`applied: false`) and provisioning applies it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteNodeVersionUpdate): The Node.js major to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteNodeVersion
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
    body: SiteNodeVersionUpdate,
) -> Response[Error | SiteNodeVersion]:
    """Switch a Node site's Node.js version.

     Sets a plain Node site's Node.js major and returns `202 Accepted`. The target must be an offered
    major (or the site's own current one); anything else is a `422`. Requires `hosting.php.manage`, the
    runtime-version key the PHP switch uses: the same roles hold it and it is the same kind of change
    (which runtime serves the site).

    **The machine serving the site is told before the row is written** (`cloudlinux-selector` for the
    Node.js selector, then a read-back). A major the machine refuses is a `422` and the row is left
    alone. A machine that cannot be reached is a `503` and nothing changes anywhere. A site with no
    machine yet records the major as desired state (`applied: false`) and provisioning applies it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteNodeVersionUpdate): The Node.js major to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteNodeVersion]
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
    body: SiteNodeVersionUpdate,
) -> Error | SiteNodeVersion | None:
    """Switch a Node site's Node.js version.

     Sets a plain Node site's Node.js major and returns `202 Accepted`. The target must be an offered
    major (or the site's own current one); anything else is a `422`. Requires `hosting.php.manage`, the
    runtime-version key the PHP switch uses: the same roles hold it and it is the same kind of change
    (which runtime serves the site).

    **The machine serving the site is told before the row is written** (`cloudlinux-selector` for the
    Node.js selector, then a read-back). A major the machine refuses is a `422` and the row is left
    alone. A machine that cannot be reached is a `503` and nothing changes anywhere. A site with no
    machine yet records the major as desired state (`applied: false`) and provisioning applies it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteNodeVersionUpdate): The Node.js major to switch a site to.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteNodeVersion
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
