from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_smart_update_list import SiteSmartUpdateList
from ...models.start_smart_update_request import StartSmartUpdateRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: StartSmartUpdateRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/smart-updates".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteSmartUpdateList | None:
    if response.status_code == 202:
        response_202 = SiteSmartUpdateList.from_dict(response.json())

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
) -> Response[Error | SiteSmartUpdateList]:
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
    body: StartSmartUpdateRequest | Unset = UNSET,
) -> Response[Error | SiteSmartUpdateList]:
    """Update plugins and themes on a staging copy first, then live only if nothing broke.

     Queues a smart update (owner #1, docs/1135 §8): a fresh staging copy, a lab screenshot, the updates
    applied to the copy, a second screenshot, a health check (WordPress loads with its plugins; the copy
    answers without a 5xx) and a pixel comparison. Live is updated only when the copy is clean and less
    than `hold_at_permille` of the page changed; otherwise the run is `held` and live is untouched. The
    copy is removed on every path. Omit `plugins`/`themes` to take everything with an update available.

    Refused `422` when the plan has no staging, the account is not in good standing, the site already
    has a staging copy (it would be overwritten) or there is nothing to update; `409` while a run is in
    flight; `503` when the queue is unreachable. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSmartUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSmartUpdateList]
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
    body: StartSmartUpdateRequest | Unset = UNSET,
) -> Error | SiteSmartUpdateList | None:
    """Update plugins and themes on a staging copy first, then live only if nothing broke.

     Queues a smart update (owner #1, docs/1135 §8): a fresh staging copy, a lab screenshot, the updates
    applied to the copy, a second screenshot, a health check (WordPress loads with its plugins; the copy
    answers without a 5xx) and a pixel comparison. Live is updated only when the copy is clean and less
    than `hold_at_permille` of the page changed; otherwise the run is `held` and live is untouched. The
    copy is removed on every path. Omit `plugins`/`themes` to take everything with an update available.

    Refused `422` when the plan has no staging, the account is not in good standing, the site already
    has a staging copy (it would be overwritten) or there is nothing to update; `409` while a run is in
    flight; `503` when the queue is unreachable. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSmartUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSmartUpdateList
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
    body: StartSmartUpdateRequest | Unset = UNSET,
) -> Response[Error | SiteSmartUpdateList]:
    """Update plugins and themes on a staging copy first, then live only if nothing broke.

     Queues a smart update (owner #1, docs/1135 §8): a fresh staging copy, a lab screenshot, the updates
    applied to the copy, a second screenshot, a health check (WordPress loads with its plugins; the copy
    answers without a 5xx) and a pixel comparison. Live is updated only when the copy is clean and less
    than `hold_at_permille` of the page changed; otherwise the run is `held` and live is untouched. The
    copy is removed on every path. Omit `plugins`/`themes` to take everything with an update available.

    Refused `422` when the plan has no staging, the account is not in good standing, the site already
    has a staging copy (it would be overwritten) or there is nothing to update; `409` while a run is in
    flight; `503` when the queue is unreachable. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSmartUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSmartUpdateList]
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
    body: StartSmartUpdateRequest | Unset = UNSET,
) -> Error | SiteSmartUpdateList | None:
    """Update plugins and themes on a staging copy first, then live only if nothing broke.

     Queues a smart update (owner #1, docs/1135 §8): a fresh staging copy, a lab screenshot, the updates
    applied to the copy, a second screenshot, a health check (WordPress loads with its plugins; the copy
    answers without a 5xx) and a pixel comparison. Live is updated only when the copy is clean and less
    than `hold_at_permille` of the page changed; otherwise the run is `held` and live is untouched. The
    copy is removed on every path. Omit `plugins`/`themes` to take everything with an update available.

    Refused `422` when the plan has no staging, the account is not in good standing, the site already
    has a staging copy (it would be overwritten) or there is nothing to update; `409` while a run is in
    flight; `503` when the queue is unreachable. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSmartUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSmartUpdateList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
