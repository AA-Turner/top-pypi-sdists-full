from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_access import ApplicationAccess
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/application-access".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationAccess | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationAccess.from_dict(response.json())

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
) -> Response[ApplicationAccess | Error]:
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
) -> Response[ApplicationAccess | Error]:
    """How to sign in to the application installed on a site (no password).

     Everything a customer needs to find their way in to the Moodle, Nextcloud, ownCloud, Joomla or
    headless CMS we installed for them: the application's name, where to sign in and the administrator
    username, plus whether a password can be revealed.

    ⛔ **This read never carries the password and is not audit-logged** (docs/72 D52510). It is safe to
    call to render a "Sign in to Moodle" style button. The password is returned only by
    `revealSiteApplicationPassword`, which is the one audited call. `can_reveal` is `false` when there
    is nothing to reveal: either the deployment has no master key configured, or the customer changed
    the password themselves (`is_custom`), and the screen must say which rather than offer a reveal that
    produces a blank.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationAccess | Error]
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
) -> ApplicationAccess | Error | None:
    """How to sign in to the application installed on a site (no password).

     Everything a customer needs to find their way in to the Moodle, Nextcloud, ownCloud, Joomla or
    headless CMS we installed for them: the application's name, where to sign in and the administrator
    username, plus whether a password can be revealed.

    ⛔ **This read never carries the password and is not audit-logged** (docs/72 D52510). It is safe to
    call to render a "Sign in to Moodle" style button. The password is returned only by
    `revealSiteApplicationPassword`, which is the one audited call. `can_reveal` is `false` when there
    is nothing to reveal: either the deployment has no master key configured, or the customer changed
    the password themselves (`is_custom`), and the screen must say which rather than offer a reveal that
    produces a blank.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationAccess | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApplicationAccess | Error]:
    """How to sign in to the application installed on a site (no password).

     Everything a customer needs to find their way in to the Moodle, Nextcloud, ownCloud, Joomla or
    headless CMS we installed for them: the application's name, where to sign in and the administrator
    username, plus whether a password can be revealed.

    ⛔ **This read never carries the password and is not audit-logged** (docs/72 D52510). It is safe to
    call to render a "Sign in to Moodle" style button. The password is returned only by
    `revealSiteApplicationPassword`, which is the one audited call. `can_reveal` is `false` when there
    is nothing to reveal: either the deployment has no master key configured, or the customer changed
    the password themselves (`is_custom`), and the screen must say which rather than offer a reveal that
    produces a blank.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationAccess | Error]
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
) -> ApplicationAccess | Error | None:
    """How to sign in to the application installed on a site (no password).

     Everything a customer needs to find their way in to the Moodle, Nextcloud, ownCloud, Joomla or
    headless CMS we installed for them: the application's name, where to sign in and the administrator
    username, plus whether a password can be revealed.

    ⛔ **This read never carries the password and is not audit-logged** (docs/72 D52510). It is safe to
    call to render a "Sign in to Moodle" style button. The password is returned only by
    `revealSiteApplicationPassword`, which is the one audited call. `can_reveal` is `false` when there
    is nothing to reveal: either the deployment has no master key configured, or the customer changed
    the password themselves (`is_custom`), and the screen must say which rather than offer a reveal that
    produces a blank.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationAccess | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
