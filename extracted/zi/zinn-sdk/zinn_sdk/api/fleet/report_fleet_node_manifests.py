from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.worker_node_manifests_request import WorkerNodeManifestsRequest
from ...models.worker_node_manifests_result import WorkerNodeManifestsResult
from ...types import Response


def _get_kwargs(
    *,
    body: WorkerNodeManifestsRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/fleet/node-manifests",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WorkerNodeManifestsResult | None:
    if response.status_code == 202:
        response_202 = WorkerNodeManifestsResult.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WorkerNodeManifestsResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerNodeManifestsRequest,
) -> Response[Error | WorkerNodeManifestsResult]:
    """A Node site's package.json or lockfile was written on the box.

     INBOX-1124B. The box's root upload watch sees a dependency manifest land directly in a Node site's
    app root by any on-box path (File Manager upload or archive extract, SFTP, SSH), and the agent posts
    the app roots here. A **trigger only**: the engine signals the debounced install workflow (`node-
    install:<site>`, one install per burst, as the site user, app restarted on success) of each of THIS
    box's Node sites at a reported app root. Other boxes' sites and unknown roots are ignored. Answers
    at once (`202`).

    Args:
        body (WorkerNodeManifestsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerNodeManifestsResult]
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
    client: AuthenticatedClient,
    body: WorkerNodeManifestsRequest,
) -> Error | WorkerNodeManifestsResult | None:
    """A Node site's package.json or lockfile was written on the box.

     INBOX-1124B. The box's root upload watch sees a dependency manifest land directly in a Node site's
    app root by any on-box path (File Manager upload or archive extract, SFTP, SSH), and the agent posts
    the app roots here. A **trigger only**: the engine signals the debounced install workflow (`node-
    install:<site>`, one install per burst, as the site user, app restarted on success) of each of THIS
    box's Node sites at a reported app root. Other boxes' sites and unknown roots are ignored. Answers
    at once (`202`).

    Args:
        body (WorkerNodeManifestsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerNodeManifestsResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: WorkerNodeManifestsRequest,
) -> Response[Error | WorkerNodeManifestsResult]:
    """A Node site's package.json or lockfile was written on the box.

     INBOX-1124B. The box's root upload watch sees a dependency manifest land directly in a Node site's
    app root by any on-box path (File Manager upload or archive extract, SFTP, SSH), and the agent posts
    the app roots here. A **trigger only**: the engine signals the debounced install workflow (`node-
    install:<site>`, one install per burst, as the site user, app restarted on success) of each of THIS
    box's Node sites at a reported app root. Other boxes' sites and unknown roots are ignored. Answers
    at once (`202`).

    Args:
        body (WorkerNodeManifestsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkerNodeManifestsResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: WorkerNodeManifestsRequest,
) -> Error | WorkerNodeManifestsResult | None:
    """A Node site's package.json or lockfile was written on the box.

     INBOX-1124B. The box's root upload watch sees a dependency manifest land directly in a Node site's
    app root by any on-box path (File Manager upload or archive extract, SFTP, SSH), and the agent posts
    the app roots here. A **trigger only**: the engine signals the debounced install workflow (`node-
    install:<site>`, one install per burst, as the site user, app restarted on success) of each of THIS
    box's Node sites at a reported app root. Other boxes' sites and unknown roots are ignored. Answers
    at once (`202`).

    Args:
        body (WorkerNodeManifestsRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkerNodeManifestsResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
