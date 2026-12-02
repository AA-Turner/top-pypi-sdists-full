from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_permission_report import SitePermissionReport
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/protection/file-permissions".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePermissionReport | None:
    if response.status_code == 200:
        response_200 = SitePermissionReport.from_dict(response.json())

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
) -> Response[Error | SitePermissionReport]:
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
) -> Response[Error | SitePermissionReport]:
    """Apply the vendor's recommended permissions on a site.

     Changes file modes on the customer's **live** files to the vendor's own recommendation.

    ⛔ **It takes no body, and that is the security property.** The check is re-run inside the same
    vendor conversation and the recommendation is applied against the handle that conversation just
    produced, so a stale `check_id` from a client cannot be replayed against files that have changed
    since. The only defensible input to an operation that alters file modes is the number the platform
    running it published moments ago.

    A report with nothing to fix is a `422` refusal rather than a silent success: *"we changed nothing"*
    and *"there was nothing to change"* are different sentences, and only one of them is reassuring.
    Files the vendor named without naming a mode are skipped, never sent with a guess.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePermissionReport]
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
) -> Error | SitePermissionReport | None:
    """Apply the vendor's recommended permissions on a site.

     Changes file modes on the customer's **live** files to the vendor's own recommendation.

    ⛔ **It takes no body, and that is the security property.** The check is re-run inside the same
    vendor conversation and the recommendation is applied against the handle that conversation just
    produced, so a stale `check_id` from a client cannot be replayed against files that have changed
    since. The only defensible input to an operation that alters file modes is the number the platform
    running it published moments ago.

    A report with nothing to fix is a `422` refusal rather than a silent success: *"we changed nothing"*
    and *"there was nothing to change"* are different sentences, and only one of them is reassuring.
    Files the vendor named without naming a mode are skipped, never sent with a guess.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePermissionReport
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePermissionReport]:
    """Apply the vendor's recommended permissions on a site.

     Changes file modes on the customer's **live** files to the vendor's own recommendation.

    ⛔ **It takes no body, and that is the security property.** The check is re-run inside the same
    vendor conversation and the recommendation is applied against the handle that conversation just
    produced, so a stale `check_id` from a client cannot be replayed against files that have changed
    since. The only defensible input to an operation that alters file modes is the number the platform
    running it published moments ago.

    A report with nothing to fix is a `422` refusal rather than a silent success: *"we changed nothing"*
    and *"there was nothing to change"* are different sentences, and only one of them is reassuring.
    Files the vendor named without naming a mode are skipped, never sent with a guess.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePermissionReport]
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
) -> Error | SitePermissionReport | None:
    """Apply the vendor's recommended permissions on a site.

     Changes file modes on the customer's **live** files to the vendor's own recommendation.

    ⛔ **It takes no body, and that is the security property.** The check is re-run inside the same
    vendor conversation and the recommendation is applied against the handle that conversation just
    produced, so a stale `check_id` from a client cannot be replayed against files that have changed
    since. The only defensible input to an operation that alters file modes is the number the platform
    running it published moments ago.

    A report with nothing to fix is a `422` refusal rather than a silent success: *"we changed nothing"*
    and *"there was nothing to change"* are different sentences, and only one of them is reassuring.
    Files the vendor named without naming a mode are skipped, never sent with a guess.

    `404` for a site with no vendor hosting package. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePermissionReport
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
