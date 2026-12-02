from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vitals_check import VitalsCheck
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    check_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/vitals/checks/{check_id}".format(
            site_id=quote(str(site_id), safe=""),
            check_id=quote(str(check_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VitalsCheck | None:
    if response.status_code == 200:
        response_200 = VitalsCheck.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VitalsCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VitalsCheck]:
    """Poll one on-demand page check.

     Returns the check's current `status` and, once it is `done`, the measurement inline as `result` —
    the same shape `getSiteVitals` returns, so a client renders one component for both.

    Scoped to the organisation **and** the site, so a check id belonging to another of the caller's own
    sites does not resolve here either: the poll URL must not become a way to enumerate what else has
    been measured.

    `failed` carries an `error` sentence written for a customer to act on — a page that is unreachable,
    blocked to crawlers, or redirecting. It is never a stack trace.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check_id=check_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | VitalsCheck | None:
    """Poll one on-demand page check.

     Returns the check's current `status` and, once it is `done`, the measurement inline as `result` —
    the same shape `getSiteVitals` returns, so a client renders one component for both.

    Scoped to the organisation **and** the site, so a check id belonging to another of the caller's own
    sites does not resolve here either: the poll URL must not become a way to enumerate what else has
    been measured.

    `failed` carries an `error` sentence written for a customer to act on — a page that is unreachable,
    blocked to crawlers, or redirecting. It is never a stack trace.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return sync_detailed(
        site_id=site_id,
        check_id=check_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VitalsCheck]:
    """Poll one on-demand page check.

     Returns the check's current `status` and, once it is `done`, the measurement inline as `result` —
    the same shape `getSiteVitals` returns, so a client renders one component for both.

    Scoped to the organisation **and** the site, so a check id belonging to another of the caller's own
    sites does not resolve here either: the poll URL must not become a way to enumerate what else has
    been measured.

    `failed` carries an `error` sentence written for a customer to act on — a page that is unreachable,
    blocked to crawlers, or redirecting. It is never a stack trace.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check_id=check_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    check_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | VitalsCheck | None:
    """Poll one on-demand page check.

     Returns the check's current `status` and, once it is `done`, the measurement inline as `result` —
    the same shape `getSiteVitals` returns, so a client renders one component for both.

    Scoped to the organisation **and** the site, so a check id belonging to another of the caller's own
    sites does not resolve here either: the poll URL must not become a way to enumerate what else has
    been measured.

    `failed` carries an `error` sentence written for a customer to act on — a page that is unreachable,
    blocked to crawlers, or redirecting. It is never a stack trace.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            check_id=check_id,
            client=client,
        )
    ).parsed
