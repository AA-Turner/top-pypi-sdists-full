from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_php_limit_overrides_response_200 import ListSitePhpLimitOverridesResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites/{site_id}/php-limit-override".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSitePhpLimitOverridesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSitePhpLimitOverridesResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSitePhpLimitOverridesResponse200]:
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
) -> Response[Error | ListSitePhpLimitOverridesResponse200]:
    """What is raised on this site right now (staff).

     The live overrides for one site, keyed by directive, newest expiry and all — so a member of staff
    can see what exists **before** revoking it.

    ⛔ `POST` and `DELETE` below shipped without this read, so revoking meant naming a directive from
    memory: the values are visible in the **customer's** panel (that is what keeps "visible to the
    customer" honest), and staff cannot read a customer's screen. The operator was guessing at a key and
    finding out from a `404`. §2.23 — a backend with no surface is unfinished work described
    flatteringly.

    An expired override is simply absent: they lapse by being read as expired rather than by a sweep, so
    a stalled job can never leave a raised ceiling in place. The audit row survives regardless — that is
    the history of why the exception was made.

    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSitePhpLimitOverridesResponse200]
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
) -> Error | ListSitePhpLimitOverridesResponse200 | None:
    """What is raised on this site right now (staff).

     The live overrides for one site, keyed by directive, newest expiry and all — so a member of staff
    can see what exists **before** revoking it.

    ⛔ `POST` and `DELETE` below shipped without this read, so revoking meant naming a directive from
    memory: the values are visible in the **customer's** panel (that is what keeps "visible to the
    customer" honest), and staff cannot read a customer's screen. The operator was guessing at a key and
    finding out from a `404`. §2.23 — a backend with no surface is unfinished work described
    flatteringly.

    An expired override is simply absent: they lapse by being read as expired rather than by a sweep, so
    a stalled job can never leave a raised ceiling in place. The audit row survives regardless — that is
    the history of why the exception was made.

    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSitePhpLimitOverridesResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListSitePhpLimitOverridesResponse200]:
    """What is raised on this site right now (staff).

     The live overrides for one site, keyed by directive, newest expiry and all — so a member of staff
    can see what exists **before** revoking it.

    ⛔ `POST` and `DELETE` below shipped without this read, so revoking meant naming a directive from
    memory: the values are visible in the **customer's** panel (that is what keeps "visible to the
    customer" honest), and staff cannot read a customer's screen. The operator was guessing at a key and
    finding out from a `404`. §2.23 — a backend with no surface is unfinished work described
    flatteringly.

    An expired override is simply absent: they lapse by being read as expired rather than by a sweep, so
    a stalled job can never leave a raised ceiling in place. The audit row survives regardless — that is
    the history of why the exception was made.

    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSitePhpLimitOverridesResponse200]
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
) -> Error | ListSitePhpLimitOverridesResponse200 | None:
    """What is raised on this site right now (staff).

     The live overrides for one site, keyed by directive, newest expiry and all — so a member of staff
    can see what exists **before** revoking it.

    ⛔ `POST` and `DELETE` below shipped without this read, so revoking meant naming a directive from
    memory: the values are visible in the **customer's** panel (that is what keeps "visible to the
    customer" honest), and staff cannot read a customer's screen. The operator was guessing at a key and
    finding out from a `404`. §2.23 — a backend with no surface is unfinished work described
    flatteringly.

    An expired override is simply absent: they lapse by being read as expired rather than by a sweep, so
    a stalled job can never leave a raised ceiling in place. The audit row survives regardless — that is
    the history of why the exception was made.

    Requires staff + `hosting.php.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSitePhpLimitOverridesResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
