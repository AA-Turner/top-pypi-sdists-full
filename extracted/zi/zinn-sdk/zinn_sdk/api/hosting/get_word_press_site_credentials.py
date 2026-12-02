from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_site_credentials import WordPressSiteCredentials
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/sites/{site_id}/credentials".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressSiteCredentials | None:
    if response.status_code == 200:
        response_200 = WordPressSiteCredentials.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WordPressSiteCredentials]:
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
) -> Response[Error | WordPressSiteCredentials]:
    """Who can sign in to this site's WordPress, and where.

     The site's WordPress administrators — read **live** from the platform, not from the stored snapshot,
    because this list is what the rotate form acts on and offering a password reset for a user deleted
    an hour ago fails confusingly. A stale list is fine on a dashboard and wrong on a form.

    ⛔⛔ **There is no `password` field and there cannot be one.** WordPress stores a hash; no plaintext
    exists on our side or theirs. A customer copies the *username* from here and, if they need a
    password, mints a new one with `rotateWordPressAdminPassword`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSiteCredentials]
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
) -> Error | WordPressSiteCredentials | None:
    """Who can sign in to this site's WordPress, and where.

     The site's WordPress administrators — read **live** from the platform, not from the stored snapshot,
    because this list is what the rotate form acts on and offering a password reset for a user deleted
    an hour ago fails confusingly. A stale list is fine on a dashboard and wrong on a form.

    ⛔⛔ **There is no `password` field and there cannot be one.** WordPress stores a hash; no plaintext
    exists on our side or theirs. A customer copies the *username* from here and, if they need a
    password, mints a new one with `rotateWordPressAdminPassword`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSiteCredentials
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressSiteCredentials]:
    """Who can sign in to this site's WordPress, and where.

     The site's WordPress administrators — read **live** from the platform, not from the stored snapshot,
    because this list is what the rotate form acts on and offering a password reset for a user deleted
    an hour ago fails confusingly. A stale list is fine on a dashboard and wrong on a form.

    ⛔⛔ **There is no `password` field and there cannot be one.** WordPress stores a hash; no plaintext
    exists on our side or theirs. A customer copies the *username* from here and, if they need a
    password, mints a new one with `rotateWordPressAdminPassword`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSiteCredentials]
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
) -> Error | WordPressSiteCredentials | None:
    """Who can sign in to this site's WordPress, and where.

     The site's WordPress administrators — read **live** from the platform, not from the stored snapshot,
    because this list is what the rotate form acts on and offering a password reset for a user deleted
    an hour ago fails confusingly. A stale list is fine on a dashboard and wrong on a form.

    ⛔⛔ **There is no `password` field and there cannot be one.** WordPress stores a hash; no plaintext
    exists on our side or theirs. A customer copies the *username* from here and, if they need a
    password, mints a new one with `rotateWordPressAdminPassword`. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSiteCredentials
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
