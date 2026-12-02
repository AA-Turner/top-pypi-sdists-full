from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_moodle_upgrade import SiteMoodleUpgrade
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/moodle-upgrade".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMoodleUpgrade | None:
    if response.status_code == 200:
        response_200 = SiteMoodleUpgrade.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMoodleUpgrade]:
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
) -> Response[Error | SiteMoodleUpgrade]:
    """Read a Moodle site's installed release, the offered upgrade and recent runs.

     The one-click Moodle upgrade (s1014, docs/1160), free on every Moodle plan. `installed` is the
    release the last check found; `available` is the highest release THIS server can run that is newer
    (any branch, so a major upgrade is the same click); `blocked` lists newer releases it cannot run,
    each with the reason (database or PHP too old, a plugin that does not support it, requirements
    unknown). `refusal` says why the button is off (`refusal.moodleUpgrade.*`), or null when
    `can_upgrade` is true. `current_run` is the upgrade in flight; `runs` the newest ten. A pure
    database read. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMoodleUpgrade]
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
) -> Error | SiteMoodleUpgrade | None:
    """Read a Moodle site's installed release, the offered upgrade and recent runs.

     The one-click Moodle upgrade (s1014, docs/1160), free on every Moodle plan. `installed` is the
    release the last check found; `available` is the highest release THIS server can run that is newer
    (any branch, so a major upgrade is the same click); `blocked` lists newer releases it cannot run,
    each with the reason (database or PHP too old, a plugin that does not support it, requirements
    unknown). `refusal` says why the button is off (`refusal.moodleUpgrade.*`), or null when
    `can_upgrade` is true. `current_run` is the upgrade in flight; `runs` the newest ten. A pure
    database read. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMoodleUpgrade
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMoodleUpgrade]:
    """Read a Moodle site's installed release, the offered upgrade and recent runs.

     The one-click Moodle upgrade (s1014, docs/1160), free on every Moodle plan. `installed` is the
    release the last check found; `available` is the highest release THIS server can run that is newer
    (any branch, so a major upgrade is the same click); `blocked` lists newer releases it cannot run,
    each with the reason (database or PHP too old, a plugin that does not support it, requirements
    unknown). `refusal` says why the button is off (`refusal.moodleUpgrade.*`), or null when
    `can_upgrade` is true. `current_run` is the upgrade in flight; `runs` the newest ten. A pure
    database read. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMoodleUpgrade]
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
) -> Error | SiteMoodleUpgrade | None:
    """Read a Moodle site's installed release, the offered upgrade and recent runs.

     The one-click Moodle upgrade (s1014, docs/1160), free on every Moodle plan. `installed` is the
    release the last check found; `available` is the highest release THIS server can run that is newer
    (any branch, so a major upgrade is the same click); `blocked` lists newer releases it cannot run,
    each with the reason (database or PHP too old, a plugin that does not support it, requirements
    unknown). `refusal` says why the button is off (`refusal.moodleUpgrade.*`), or null when
    `can_upgrade` is true. `current_run` is the upgrade in flight; `runs` the newest ten. A pure
    database read. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMoodleUpgrade
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
