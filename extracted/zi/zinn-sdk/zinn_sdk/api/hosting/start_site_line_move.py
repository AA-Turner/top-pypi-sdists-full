from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_line_move import SiteLineMove
from ...models.start_site_line_move_body import StartSiteLineMoveBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: StartSiteLineMoveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/line-move".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteLineMove | None:
    if response.status_code == 202:
        response_202 = SiteLineMove.from_dict(response.json())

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
) -> Response[Error | SiteLineMove]:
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
    body: StartSiteLineMoveBody,
) -> Response[Error | SiteLineMove]:
    """Move this site to another hosting type (audited).

     Re-points the site to a free slot of `product_line`, re-stamps its line, and starts the site move to
    a server of that line in `region` (else the site's own city), chosen by the engine. Never charges.
    Refused with a `422` naming the reason (`NOT_OFFERED`, `NOT_ON_FLEET`, `NEEDS_PLAN`, `NO_CAPACITY`,
    `REGION_UNAVAILABLE`, `CHOOSE_REGION` when the site's own city has no such server and none was
    chosen) or a `409` while a move is open (`MOVE_IN_PROGRESS`). Requires `sites.create`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteLineMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLineMove]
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
    body: StartSiteLineMoveBody,
) -> Error | SiteLineMove | None:
    """Move this site to another hosting type (audited).

     Re-points the site to a free slot of `product_line`, re-stamps its line, and starts the site move to
    a server of that line in `region` (else the site's own city), chosen by the engine. Never charges.
    Refused with a `422` naming the reason (`NOT_OFFERED`, `NOT_ON_FLEET`, `NEEDS_PLAN`, `NO_CAPACITY`,
    `REGION_UNAVAILABLE`, `CHOOSE_REGION` when the site's own city has no such server and none was
    chosen) or a `409` while a move is open (`MOVE_IN_PROGRESS`). Requires `sites.create`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteLineMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLineMove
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
    body: StartSiteLineMoveBody,
) -> Response[Error | SiteLineMove]:
    """Move this site to another hosting type (audited).

     Re-points the site to a free slot of `product_line`, re-stamps its line, and starts the site move to
    a server of that line in `region` (else the site's own city), chosen by the engine. Never charges.
    Refused with a `422` naming the reason (`NOT_OFFERED`, `NOT_ON_FLEET`, `NEEDS_PLAN`, `NO_CAPACITY`,
    `REGION_UNAVAILABLE`, `CHOOSE_REGION` when the site's own city has no such server and none was
    chosen) or a `409` while a move is open (`MOVE_IN_PROGRESS`). Requires `sites.create`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteLineMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteLineMove]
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
    body: StartSiteLineMoveBody,
) -> Error | SiteLineMove | None:
    """Move this site to another hosting type (audited).

     Re-points the site to a free slot of `product_line`, re-stamps its line, and starts the site move to
    a server of that line in `region` (else the site's own city), chosen by the engine. Never charges.
    Refused with a `422` naming the reason (`NOT_OFFERED`, `NOT_ON_FLEET`, `NEEDS_PLAN`, `NO_CAPACITY`,
    `REGION_UNAVAILABLE`, `CHOOSE_REGION` when the site's own city has no such server and none was
    chosen) or a `409` while a move is open (`MOVE_IN_PROGRESS`). Requires `sites.create`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartSiteLineMoveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteLineMove
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
