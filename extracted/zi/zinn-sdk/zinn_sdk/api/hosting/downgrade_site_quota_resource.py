from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.downgrade_site_quota_resource_resource import DowngradeSiteQuotaResourceResource
from ...models.error import Error
from ...models.site_quota_downgrade_request import SiteQuotaDowngradeRequest
from ...models.site_quota_resource import SiteQuotaResource
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    resource: DowngradeSiteQuotaResourceResource,
    *,
    body: SiteQuotaDowngradeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/quota/resources/{resource}/downgrade".format(
            site_id=quote(str(site_id), safe=""),
            resource=quote(str(resource), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteQuotaResource | None:
    if response.status_code == 200:
        response_200 = SiteQuotaResource.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteQuotaResource]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    resource: DowngradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaDowngradeRequest,
) -> Response[Error | SiteQuotaResource]:
    """Reduce a site's allowance — refused while the site is over the target.

     Owner ruling: downgrades are allowed **only when the site is not over the limit**. The check is made
    against a **live** reading of the box, not a stored sample: a downgrade is an irreversible narrowing
    the customer meets at their next write, so an hour-old figure could license one that is already
    breached.

    ⛔ An **unreadable** usage is a refusal, not a pass. If the box cannot be measured the request
    answers `422`; "we could not tell, so we allowed it" is how a customer ends up above a ceiling they
    did not choose.

    The `422` body names the real numbers — *"This site is using 1.90 GB of disk, which is more than the
    1.00 GB you asked for"* — because a customer told only "you cannot reduce this" files a ticket, and
    one told the figures deletes something. Purchased grants for the resource are revoked so the ceiling
    **is** the number asked for; staff gestures are deliberately left alone. Requires `sites.view` and
    `hosting.quota.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (DowngradeSiteQuotaResourceResource):
        body (SiteQuotaDowngradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResource]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        resource=resource,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    resource: DowngradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaDowngradeRequest,
) -> Error | SiteQuotaResource | None:
    """Reduce a site's allowance — refused while the site is over the target.

     Owner ruling: downgrades are allowed **only when the site is not over the limit**. The check is made
    against a **live** reading of the box, not a stored sample: a downgrade is an irreversible narrowing
    the customer meets at their next write, so an hour-old figure could license one that is already
    breached.

    ⛔ An **unreadable** usage is a refusal, not a pass. If the box cannot be measured the request
    answers `422`; "we could not tell, so we allowed it" is how a customer ends up above a ceiling they
    did not choose.

    The `422` body names the real numbers — *"This site is using 1.90 GB of disk, which is more than the
    1.00 GB you asked for"* — because a customer told only "you cannot reduce this" files a ticket, and
    one told the figures deletes something. Purchased grants for the resource are revoked so the ceiling
    **is** the number asked for; staff gestures are deliberately left alone. Requires `sites.view` and
    `hosting.quota.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (DowngradeSiteQuotaResourceResource):
        body (SiteQuotaDowngradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResource
    """

    return sync_detailed(
        site_id=site_id,
        resource=resource,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    resource: DowngradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaDowngradeRequest,
) -> Response[Error | SiteQuotaResource]:
    """Reduce a site's allowance — refused while the site is over the target.

     Owner ruling: downgrades are allowed **only when the site is not over the limit**. The check is made
    against a **live** reading of the box, not a stored sample: a downgrade is an irreversible narrowing
    the customer meets at their next write, so an hour-old figure could license one that is already
    breached.

    ⛔ An **unreadable** usage is a refusal, not a pass. If the box cannot be measured the request
    answers `422`; "we could not tell, so we allowed it" is how a customer ends up above a ceiling they
    did not choose.

    The `422` body names the real numbers — *"This site is using 1.90 GB of disk, which is more than the
    1.00 GB you asked for"* — because a customer told only "you cannot reduce this" files a ticket, and
    one told the figures deletes something. Purchased grants for the resource are revoked so the ceiling
    **is** the number asked for; staff gestures are deliberately left alone. Requires `sites.view` and
    `hosting.quota.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (DowngradeSiteQuotaResourceResource):
        body (SiteQuotaDowngradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResource]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        resource=resource,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    resource: DowngradeSiteQuotaResourceResource,
    *,
    client: AuthenticatedClient | Client,
    body: SiteQuotaDowngradeRequest,
) -> Error | SiteQuotaResource | None:
    """Reduce a site's allowance — refused while the site is over the target.

     Owner ruling: downgrades are allowed **only when the site is not over the limit**. The check is made
    against a **live** reading of the box, not a stored sample: a downgrade is an irreversible narrowing
    the customer meets at their next write, so an hour-old figure could license one that is already
    breached.

    ⛔ An **unreadable** usage is a refusal, not a pass. If the box cannot be measured the request
    answers `422`; "we could not tell, so we allowed it" is how a customer ends up above a ceiling they
    did not choose.

    The `422` body names the real numbers — *"This site is using 1.90 GB of disk, which is more than the
    1.00 GB you asked for"* — because a customer told only "you cannot reduce this" files a ticket, and
    one told the figures deletes something. Purchased grants for the resource are revoked so the ceiling
    **is** the number asked for; staff gestures are deliberately left alone. Requires `sites.view` and
    `hosting.quota.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        resource (DowngradeSiteQuotaResourceResource):
        body (SiteQuotaDowngradeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResource
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            resource=resource,
            client=client,
            body=body,
        )
    ).parsed
