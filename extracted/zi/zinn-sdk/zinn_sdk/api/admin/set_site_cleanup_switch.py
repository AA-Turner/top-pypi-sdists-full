from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_cleanup_switch_body import SetSiteCleanupSwitchBody
from ...models.set_site_cleanup_switch_response_200 import SetSiteCleanupSwitchResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: SetSiteCleanupSwitchBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/site-cleanup/switch",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetSiteCleanupSwitchResponse200 | None:
    if response.status_code == 200:
        response_200 = SetSiteCleanupSwitchResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | SetSiteCleanupSwitchResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteCleanupSwitchBody,
) -> Response[Error | SetSiteCleanupSwitchResponse200]:
    """Switch the abandoned-site clean-up on or off (staff, audited).

     Ships OFF: with it off the daily sweep (`zinn-site-cleanup`, 06:45 UTC) warns nobody and removes
    nothing. Turning it on sends the 14-day warning first; nothing is removed on the first run.
    `trial_purge_live` (optional; omitted = unchanged; ships false) turns the UNPAID-trial deletion on:
    its first run sends the warning e-mails only, and no trial site or backup is deleted before 7 full
    days after a warning e-mail was SENT; false is the off lever. Every change is audited with the value
    before. Requires `sites.delete`.

    Args:
        body (SetSiteCleanupSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetSiteCleanupSwitchResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteCleanupSwitchBody,
) -> Error | SetSiteCleanupSwitchResponse200 | None:
    """Switch the abandoned-site clean-up on or off (staff, audited).

     Ships OFF: with it off the daily sweep (`zinn-site-cleanup`, 06:45 UTC) warns nobody and removes
    nothing. Turning it on sends the 14-day warning first; nothing is removed on the first run.
    `trial_purge_live` (optional; omitted = unchanged; ships false) turns the UNPAID-trial deletion on:
    its first run sends the warning e-mails only, and no trial site or backup is deleted before 7 full
    days after a warning e-mail was SENT; false is the off lever. Every change is audited with the value
    before. Requires `sites.delete`.

    Args:
        body (SetSiteCleanupSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetSiteCleanupSwitchResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteCleanupSwitchBody,
) -> Response[Error | SetSiteCleanupSwitchResponse200]:
    """Switch the abandoned-site clean-up on or off (staff, audited).

     Ships OFF: with it off the daily sweep (`zinn-site-cleanup`, 06:45 UTC) warns nobody and removes
    nothing. Turning it on sends the 14-day warning first; nothing is removed on the first run.
    `trial_purge_live` (optional; omitted = unchanged; ships false) turns the UNPAID-trial deletion on:
    its first run sends the warning e-mails only, and no trial site or backup is deleted before 7 full
    days after a warning e-mail was SENT; false is the off lever. Every change is audited with the value
    before. Requires `sites.delete`.

    Args:
        body (SetSiteCleanupSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetSiteCleanupSwitchResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetSiteCleanupSwitchBody,
) -> Error | SetSiteCleanupSwitchResponse200 | None:
    """Switch the abandoned-site clean-up on or off (staff, audited).

     Ships OFF: with it off the daily sweep (`zinn-site-cleanup`, 06:45 UTC) warns nobody and removes
    nothing. Turning it on sends the 14-day warning first; nothing is removed on the first run.
    `trial_purge_live` (optional; omitted = unchanged; ships false) turns the UNPAID-trial deletion on:
    its first run sends the warning e-mails only, and no trial site or backup is deleted before 7 full
    days after a warning e-mail was SENT; false is the off lever. Every change is audited with the value
    before. Requires `sites.delete`.

    Args:
        body (SetSiteCleanupSwitchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetSiteCleanupSwitchResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
