from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_staging import SiteWordPressStaging
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/staging/reinstall".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressStaging | None:
    if response.status_code == 202:
        response_202 = SiteWordPressStaging.from_dict(response.json())

        return response_202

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
) -> Response[Error | SiteWordPressStaging]:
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
) -> Response[Error | SiteWordPressStaging]:
    """Reinstall the WordPress on a site's staging copy (WordPress copies only).

     Replaces WordPress on the **staging** copy only. Refused `422` when there is no staging copy, so it
    can never be a live reinstall by another name — that is `reinstallSiteWordPress`, on its own path.

    `202` and the whole staging state, including the queued operation in `operations` — the reinstall
    runs on the platform's queue, so the status means *accepted* and the operation row is what says
    whether it finished. `404` for a site whose platform has no WordPress to manage. A staging copy of a
    non-WordPress stack has no WordPress to reinstall: `reinstallable` is `false` on its state and this
    call is refused `422`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
) -> Error | SiteWordPressStaging | None:
    """Reinstall the WordPress on a site's staging copy (WordPress copies only).

     Replaces WordPress on the **staging** copy only. Refused `422` when there is no staging copy, so it
    can never be a live reinstall by another name — that is `reinstallSiteWordPress`, on its own path.

    `202` and the whole staging state, including the queued operation in `operations` — the reinstall
    runs on the platform's queue, so the status means *accepted* and the operation row is what says
    whether it finished. `404` for a site whose platform has no WordPress to manage. A staging copy of a
    non-WordPress stack has no WordPress to reinstall: `reinstallable` is `false` on its state and this
    call is refused `422`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressStaging]:
    """Reinstall the WordPress on a site's staging copy (WordPress copies only).

     Replaces WordPress on the **staging** copy only. Refused `422` when there is no staging copy, so it
    can never be a live reinstall by another name — that is `reinstallSiteWordPress`, on its own path.

    `202` and the whole staging state, including the queued operation in `operations` — the reinstall
    runs on the platform's queue, so the status means *accepted* and the operation row is what says
    whether it finished. `404` for a site whose platform has no WordPress to manage. A staging copy of a
    non-WordPress stack has no WordPress to reinstall: `reinstallable` is `false` on its state and this
    call is refused `422`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressStaging]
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
) -> Error | SiteWordPressStaging | None:
    """Reinstall the WordPress on a site's staging copy (WordPress copies only).

     Replaces WordPress on the **staging** copy only. Refused `422` when there is no staging copy, so it
    can never be a live reinstall by another name — that is `reinstallSiteWordPress`, on its own path.

    `202` and the whole staging state, including the queued operation in `operations` — the reinstall
    runs on the platform's queue, so the status means *accepted* and the operation row is what says
    whether it finished. `404` for a site whose platform has no WordPress to manage. A staging copy of a
    non-WordPress stack has no WordPress to reinstall: `reinstallable` is `false` on its state and this
    call is refused `422`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressStaging
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
