from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.build_log import BuildLog
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    deployment_id: UUID,
    *,
    after: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["after"] = after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/deployments/{deployment_id}/build-log".format(
            site_id=quote(str(site_id), safe=""),
            deployment_id=quote(str(deployment_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BuildLog | Error | None:
    if response.status_code == 200:
        response_200 = BuildLog.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BuildLog | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = 0,
) -> Response[BuildLog | Error]:
    """The hosting provider's own build log for one deploy.

     Distinct from the `log` on `GET /deployments/{deploymentId}`, which is the platform's own five steps
    and is the same five whether a build succeeded or failed. When a build fails this is the only text
    that says WHY. Tail it with `after` while `complete` is false; `after` is a line offset so a live
    tail is incremental rather than re-fetching a growing log. A provider that publishes no build log,
    or a deploy that rebuilt nothing, returns `UNPROCESSABLE_ENTITY` with the reason — never an empty
    log, which would read as "your build printed nothing". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuildLog | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        deployment_id=deployment_id,
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = 0,
) -> BuildLog | Error | None:
    """The hosting provider's own build log for one deploy.

     Distinct from the `log` on `GET /deployments/{deploymentId}`, which is the platform's own five steps
    and is the same five whether a build succeeded or failed. When a build fails this is the only text
    that says WHY. Tail it with `after` while `complete` is false; `after` is a line offset so a live
    tail is incremental rather than re-fetching a growing log. A provider that publishes no build log,
    or a deploy that rebuilt nothing, returns `UNPROCESSABLE_ENTITY` with the reason — never an empty
    log, which would read as "your build printed nothing". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuildLog | Error
    """

    return sync_detailed(
        site_id=site_id,
        deployment_id=deployment_id,
        client=client,
        after=after,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = 0,
) -> Response[BuildLog | Error]:
    """The hosting provider's own build log for one deploy.

     Distinct from the `log` on `GET /deployments/{deploymentId}`, which is the platform's own five steps
    and is the same five whether a build succeeded or failed. When a build fails this is the only text
    that says WHY. Tail it with `after` while `complete` is false; `after` is a line offset so a live
    tail is incremental rather than re-fetching a growing log. A provider that publishes no build log,
    or a deploy that rebuilt nothing, returns `UNPROCESSABLE_ENTITY` with the reason — never an empty
    log, which would read as "your build printed nothing". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BuildLog | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        deployment_id=deployment_id,
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    after: int | Unset = 0,
) -> BuildLog | Error | None:
    """The hosting provider's own build log for one deploy.

     Distinct from the `log` on `GET /deployments/{deploymentId}`, which is the platform's own five steps
    and is the same five whether a build succeeded or failed. When a build fails this is the only text
    that says WHY. Tail it with `after` while `complete` is false; `after` is a line offset so a live
    tail is incremental rather than re-fetching a growing log. A provider that publishes no build log,
    or a deploy that rebuilt nothing, returns `UNPROCESSABLE_ENTITY` with the reason — never an empty
    log, which would read as "your build printed nothing". Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BuildLog | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            deployment_id=deployment_id,
            client=client,
            after=after,
        )
    ).parsed
