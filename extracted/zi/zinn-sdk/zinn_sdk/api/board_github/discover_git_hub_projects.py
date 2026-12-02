from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_discovery import GitHubProjectDiscovery
from ...models.git_hub_project_discovery_result import GitHubProjectDiscoveryResult
from ...types import Response


def _get_kwargs(
    *,
    body: GitHubProjectDiscovery,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/discover",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectDiscoveryResult | None:
    if response.status_code == 200:
        response_200 = GitHubProjectDiscoveryResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectDiscoveryResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectDiscovery,
) -> Response[Error | GitHubProjectDiscoveryResult]:
    """List the GitHub Projects a credential can see.

     Asked before anything is linked, so the customer picks a project from a list rather than pasting a
    node id. Reads **both** owner shapes — GitHub's `organization` query returns null for a user login
    and `user` returns null for an org login, so a single-shape read would answer "no projects" for half
    of all customers with no error anywhere.

    `count` is returned beside `projects` deliberately: an owner with genuinely no projects and a
    credential that cannot *see* any would otherwise be the same empty array.

    Args:
        body (GitHubProjectDiscovery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectDiscoveryResult]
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
    client: AuthenticatedClient | Client,
    body: GitHubProjectDiscovery,
) -> Error | GitHubProjectDiscoveryResult | None:
    """List the GitHub Projects a credential can see.

     Asked before anything is linked, so the customer picks a project from a list rather than pasting a
    node id. Reads **both** owner shapes — GitHub's `organization` query returns null for a user login
    and `user` returns null for an org login, so a single-shape read would answer "no projects" for half
    of all customers with no error anywhere.

    `count` is returned beside `projects` deliberately: an owner with genuinely no projects and a
    credential that cannot *see* any would otherwise be the same empty array.

    Args:
        body (GitHubProjectDiscovery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectDiscoveryResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectDiscovery,
) -> Response[Error | GitHubProjectDiscoveryResult]:
    """List the GitHub Projects a credential can see.

     Asked before anything is linked, so the customer picks a project from a list rather than pasting a
    node id. Reads **both** owner shapes — GitHub's `organization` query returns null for a user login
    and `user` returns null for an org login, so a single-shape read would answer "no projects" for half
    of all customers with no error anywhere.

    `count` is returned beside `projects` deliberately: an owner with genuinely no projects and a
    credential that cannot *see* any would otherwise be the same empty array.

    Args:
        body (GitHubProjectDiscovery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectDiscoveryResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectDiscovery,
) -> Error | GitHubProjectDiscoveryResult | None:
    """List the GitHub Projects a credential can see.

     Asked before anything is linked, so the customer picks a project from a list rather than pasting a
    node id. Reads **both** owner shapes — GitHub's `organization` query returns null for a user login
    and `user` returns null for an org login, so a single-shape read would answer "no projects" for half
    of all customers with no error anywhere.

    `count` is returned beside `projects` deliberately: an owner with genuinely no projects and a
    credential that cannot *see* any would otherwise be the same empty array.

    Args:
        body (GitHubProjectDiscovery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectDiscoveryResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
