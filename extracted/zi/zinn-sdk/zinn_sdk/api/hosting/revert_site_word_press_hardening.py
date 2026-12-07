from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.revert_site_word_press_hardening_check import RevertSiteWordPressHardeningCheck
from ...models.site_word_press_hardening import SiteWordPressHardening
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    check: RevertSiteWordPressHardeningCheck,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/hardening/{check}/revert".format(
            site_id=quote(str(site_id), safe=""),
            check=quote(str(check), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressHardening | None:
    if response.status_code == 200:
        response_200 = SiteWordPressHardening.from_dict(response.json())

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
) -> Response[Error | SiteWordPressHardening]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    check: RevertSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressHardening]:
    """Revert one hardening measure applied from this panel (P3-070).

     Writes back exactly what the measure overwrote when it was applied (recorded at apply time), and
    audit-logs `wordpress.hardening.<check>.revert`. A measure not applied from this panel, and the
    fresh secret keys, have no revert (422). Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (RevertSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressHardening]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check=check,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    check: RevertSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressHardening | None:
    """Revert one hardening measure applied from this panel (P3-070).

     Writes back exactly what the measure overwrote when it was applied (recorded at apply time), and
    audit-logs `wordpress.hardening.<check>.revert`. A measure not applied from this panel, and the
    fresh secret keys, have no revert (422). Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (RevertSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressHardening
    """

    return sync_detailed(
        site_id=site_id,
        check=check,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    check: RevertSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressHardening]:
    """Revert one hardening measure applied from this panel (P3-070).

     Writes back exactly what the measure overwrote when it was applied (recorded at apply time), and
    audit-logs `wordpress.hardening.<check>.revert`. A measure not applied from this panel, and the
    fresh secret keys, have no revert (422). Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (RevertSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressHardening]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        check=check,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    check: RevertSiteWordPressHardeningCheck,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressHardening | None:
    """Revert one hardening measure applied from this panel (P3-070).

     Writes back exactly what the measure overwrote when it was applied (recorded at apply time), and
    audit-logs `wordpress.hardening.<check>.revert`. A measure not applied from this panel, and the
    fresh secret keys, have no revert (422). Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        check (RevertSiteWordPressHardeningCheck):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressHardening
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            check=check,
            client=client,
        )
    ).parsed
