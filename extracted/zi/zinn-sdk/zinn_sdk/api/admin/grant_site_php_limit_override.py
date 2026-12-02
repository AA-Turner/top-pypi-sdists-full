from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_limit_override import SitePhpLimitOverride
from ...models.site_php_limit_override_request import SitePhpLimitOverrideRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePhpLimitOverrideRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/php-limit-override".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePhpLimitOverride | None:
    if response.status_code == 201:
        response_201 = SitePhpLimitOverride.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePhpLimitOverride]:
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
    body: SitePhpLimitOverrideRequest,
) -> Response[Error | SitePhpLimitOverride]:
    """Raise one plan-capped php.ini directive for a site, temporarily.

     Raises a single capped directive above what the site's plan sold, for a stated reason and a stated
    time.

    `reason` and `expires_at` are **required**, not conventions. An override that could be created
    without either is exactly the invisible, permanent exception this design forbids: the customer
    cannot see it to tell you when it stopped mattering, and nobody else ever will. The maximum term is
    90 days — long enough for a genuine migration or a seasonal peak, short enough that renewing it
    leaves a second audit row recording that the decision was taken again.

    Only a `capped` directive can be raised. A `free` one needs no override because the customer can
    already set it, and a staff-only one is not a limit — it is the isolation boundary. Requires staff +
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpLimitOverrideRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpLimitOverride]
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
    body: SitePhpLimitOverrideRequest,
) -> Error | SitePhpLimitOverride | None:
    """Raise one plan-capped php.ini directive for a site, temporarily.

     Raises a single capped directive above what the site's plan sold, for a stated reason and a stated
    time.

    `reason` and `expires_at` are **required**, not conventions. An override that could be created
    without either is exactly the invisible, permanent exception this design forbids: the customer
    cannot see it to tell you when it stopped mattering, and nobody else ever will. The maximum term is
    90 days — long enough for a genuine migration or a seasonal peak, short enough that renewing it
    leaves a second audit row recording that the decision was taken again.

    Only a `capped` directive can be raised. A `free` one needs no override because the customer can
    already set it, and a staff-only one is not a limit — it is the isolation boundary. Requires staff +
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpLimitOverrideRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpLimitOverride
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
    body: SitePhpLimitOverrideRequest,
) -> Response[Error | SitePhpLimitOverride]:
    """Raise one plan-capped php.ini directive for a site, temporarily.

     Raises a single capped directive above what the site's plan sold, for a stated reason and a stated
    time.

    `reason` and `expires_at` are **required**, not conventions. An override that could be created
    without either is exactly the invisible, permanent exception this design forbids: the customer
    cannot see it to tell you when it stopped mattering, and nobody else ever will. The maximum term is
    90 days — long enough for a genuine migration or a seasonal peak, short enough that renewing it
    leaves a second audit row recording that the decision was taken again.

    Only a `capped` directive can be raised. A `free` one needs no override because the customer can
    already set it, and a staff-only one is not a limit — it is the isolation boundary. Requires staff +
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpLimitOverrideRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpLimitOverride]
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
    body: SitePhpLimitOverrideRequest,
) -> Error | SitePhpLimitOverride | None:
    """Raise one plan-capped php.ini directive for a site, temporarily.

     Raises a single capped directive above what the site's plan sold, for a stated reason and a stated
    time.

    `reason` and `expires_at` are **required**, not conventions. An override that could be created
    without either is exactly the invisible, permanent exception this design forbids: the customer
    cannot see it to tell you when it stopped mattering, and nobody else ever will. The maximum term is
    90 days — long enough for a genuine migration or a seasonal peak, short enough that renewing it
    leaves a second audit row recording that the decision was taken again.

    Only a `capped` directive can be raised. A `free` one needs no override because the customer can
    already set it, and a staff-only one is not a limit — it is the isolation boundary. Requires staff +
    `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpLimitOverrideRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpLimitOverride
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
