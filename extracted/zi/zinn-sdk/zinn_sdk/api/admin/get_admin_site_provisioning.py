from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_provisioning import AdminSiteProvisioning
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/provisioning".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminSiteProvisioning | Error | None:
    if response.status_code == 200:
        response_200 = AdminSiteProvisioning.from_dict(response.json())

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
) -> Response[AdminSiteProvisioning | Error]:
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
) -> Response[AdminSiteProvisioning | Error]:
    """The provisioning run that built this site (staff).

     The site → workflow half of the provisioning join: the Temporal run for this site (`WorkflowId =
    "provision-site:{siteId}"`), with its status, duration and — if it failed — why. This is the answer
    to "why did this customer's site fail?", which was previously guessed from timestamps because
    nothing linked a site to the run that built it.

    `task` is `null` when Temporal has no run for the site (created before the starter existed, or aged
    out of retention) — deliberately distinct from the `503`, which means the run store could not be
    reached at all. Served separately from `getAdminSite` so that a Temporal outage cannot stop the site
    drawer opening with every database fact in it. Requires staff + `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteProvisioning | Error]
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
) -> AdminSiteProvisioning | Error | None:
    """The provisioning run that built this site (staff).

     The site → workflow half of the provisioning join: the Temporal run for this site (`WorkflowId =
    "provision-site:{siteId}"`), with its status, duration and — if it failed — why. This is the answer
    to "why did this customer's site fail?", which was previously guessed from timestamps because
    nothing linked a site to the run that built it.

    `task` is `null` when Temporal has no run for the site (created before the starter existed, or aged
    out of retention) — deliberately distinct from the `503`, which means the run store could not be
    reached at all. Served separately from `getAdminSite` so that a Temporal outage cannot stop the site
    drawer opening with every database fact in it. Requires staff + `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteProvisioning | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminSiteProvisioning | Error]:
    """The provisioning run that built this site (staff).

     The site → workflow half of the provisioning join: the Temporal run for this site (`WorkflowId =
    "provision-site:{siteId}"`), with its status, duration and — if it failed — why. This is the answer
    to "why did this customer's site fail?", which was previously guessed from timestamps because
    nothing linked a site to the run that built it.

    `task` is `null` when Temporal has no run for the site (created before the starter existed, or aged
    out of retention) — deliberately distinct from the `503`, which means the run store could not be
    reached at all. Served separately from `getAdminSite` so that a Temporal outage cannot stop the site
    drawer opening with every database fact in it. Requires staff + `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSiteProvisioning | Error]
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
) -> AdminSiteProvisioning | Error | None:
    """The provisioning run that built this site (staff).

     The site → workflow half of the provisioning join: the Temporal run for this site (`WorkflowId =
    "provision-site:{siteId}"`), with its status, duration and — if it failed — why. This is the answer
    to "why did this customer's site fail?", which was previously guessed from timestamps because
    nothing linked a site to the run that built it.

    `task` is `null` when Temporal has no run for the site (created before the starter existed, or aged
    out of retention) — deliberately distinct from the `503`, which means the run store could not be
    reached at all. Served separately from `getAdminSite` so that a Temporal outage cannot stop the site
    drawer opening with every database fact in it. Requires staff + `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSiteProvisioning | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
