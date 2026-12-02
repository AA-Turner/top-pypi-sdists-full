from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cleaner import SiteCleaner
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cleaner/stop".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCleaner | None:
    if response.status_code == 200:
        response_200 = SiteCleaner.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteCleaner]:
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
) -> Response[Error | SiteCleaner]:
    """Stop the account's Site Cleaner renewing.

     Stops the renewal of the `site_cleaner` / `site_cleaner_yearly` add-on on the site's account (one
    subscription covers every website, so this stops it for all of them). The Site Cleaner keeps working
    until the day before the next renewal date (`ends_on`) and is not refunded, like every other add-on
    a customer stops themselves; backups already taken are kept their usual 7 days. An account without
    the add-on is `422`. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
) -> Error | SiteCleaner | None:
    """Stop the account's Site Cleaner renewing.

     Stops the renewal of the `site_cleaner` / `site_cleaner_yearly` add-on on the site's account (one
    subscription covers every website, so this stops it for all of them). The Site Cleaner keeps working
    until the day before the next renewal date (`ends_on`) and is not refunded, like every other add-on
    a customer stops themselves; backups already taken are kept their usual 7 days. An account without
    the add-on is `422`. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCleaner]:
    """Stop the account's Site Cleaner renewing.

     Stops the renewal of the `site_cleaner` / `site_cleaner_yearly` add-on on the site's account (one
    subscription covers every website, so this stops it for all of them). The Site Cleaner keeps working
    until the day before the next renewal date (`ends_on`) and is not refunded, like every other add-on
    a customer stops themselves; backups already taken are kept their usual 7 days. An account without
    the add-on is `422`. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
) -> Error | SiteCleaner | None:
    """Stop the account's Site Cleaner renewing.

     Stops the renewal of the `site_cleaner` / `site_cleaner_yearly` add-on on the site's account (one
    subscription covers every website, so this stops it for all of them). The Site Cleaner keeps working
    until the day before the next renewal date (`ends_on`) and is not refunded, like every other add-on
    a customer stops themselves; backups already taken are kept their usual 7 days. An account without
    the add-on is `422`. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
