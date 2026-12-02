from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_deployment_detail import SiteDeploymentDetail
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    deployment_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/deployments/{deployment_id}/redeploy".format(
            site_id=quote(str(site_id), safe=""),
            deployment_id=quote(str(deployment_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDeploymentDetail | None:
    if response.status_code == 202:
        response_202 = SiteDeploymentDetail.from_dict(response.json())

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
) -> Response[Error | SiteDeploymentDetail]:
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
) -> Response[Error | SiteDeploymentDetail]:
    """Roll back by re-publishing an earlier deploy's commit.

     Rollback is a forward deploy of the recorded commit, not a provider-side pointer move — a provider
    rollback promotes a deployment that provider still holds, so it silently does nothing once that has
    expired, behaves differently on each backend, and leaves our history naming a commit the site is not
    on. A deployment with no recorded commit returns `UNPROCESSABLE_ENTITY`. Requires
    `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeploymentDetail]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        deployment_id=deployment_id,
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
) -> Error | SiteDeploymentDetail | None:
    """Roll back by re-publishing an earlier deploy's commit.

     Rollback is a forward deploy of the recorded commit, not a provider-side pointer move — a provider
    rollback promotes a deployment that provider still holds, so it silently does nothing once that has
    expired, behaves differently on each backend, and leaves our history naming a commit the site is not
    on. A deployment with no recorded commit returns `UNPROCESSABLE_ENTITY`. Requires
    `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeploymentDetail
    """

    return sync_detailed(
        site_id=site_id,
        deployment_id=deployment_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDeploymentDetail]:
    """Roll back by re-publishing an earlier deploy's commit.

     Rollback is a forward deploy of the recorded commit, not a provider-side pointer move — a provider
    rollback promotes a deployment that provider still holds, so it silently does nothing once that has
    expired, behaves differently on each backend, and leaves our history naming a commit the site is not
    on. A deployment with no recorded commit returns `UNPROCESSABLE_ENTITY`. Requires
    `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDeploymentDetail]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        deployment_id=deployment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    deployment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDeploymentDetail | None:
    """Roll back by re-publishing an earlier deploy's commit.

     Rollback is a forward deploy of the recorded commit, not a provider-side pointer move — a provider
    rollback promotes a deployment that provider still holds, so it silently does nothing once that has
    expired, behaves differently on each backend, and leaves our history naming a commit the site is not
    on. A deployment with no recorded commit returns `UNPROCESSABLE_ENTITY`. Requires
    `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        deployment_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDeploymentDetail
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            deployment_id=deployment_id,
            client=client,
        )
    ).parsed
