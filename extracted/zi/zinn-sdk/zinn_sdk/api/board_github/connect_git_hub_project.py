from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_connect import GitHubProjectConnect
from ...models.git_hub_project_link import GitHubProjectLink
from ...types import Response


def _get_kwargs(
    *,
    body: GitHubProjectConnect,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/links",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectLink | None:
    if response.status_code == 201:
        response_201 = GitHubProjectLink.from_dict(response.json())

        return response_201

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
) -> Response[Error | GitHubProjectLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectConnect,
) -> Response[Error | GitHubProjectLink]:
    """Connect a GitHub Project to this organisation.

     Two-way from the moment it is connected (owner ruling, 2026-09-03). The first sync runs inside this
    request, so the 201 already carries the project's fields — a connect that returned an empty board
    and left the customer waiting for the sweep would read as a broken connection.

    `auth_kind: app` stores only the **installation id**, which is public and appears in the customer's
    own install URL; nothing long-lived is at rest and an hour-long token is minted per use. `auth_kind:
    pat` writes the token straight to Vault and never echoes it.

    Args:
        body (GitHubProjectConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLink]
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
    body: GitHubProjectConnect,
) -> Error | GitHubProjectLink | None:
    """Connect a GitHub Project to this organisation.

     Two-way from the moment it is connected (owner ruling, 2026-09-03). The first sync runs inside this
    request, so the 201 already carries the project's fields — a connect that returned an empty board
    and left the customer waiting for the sweep would read as a broken connection.

    `auth_kind: app` stores only the **installation id**, which is public and appears in the customer's
    own install URL; nothing long-lived is at rest and an hour-long token is minted per use. `auth_kind:
    pat` writes the token straight to Vault and never echoes it.

    Args:
        body (GitHubProjectConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLink
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectConnect,
) -> Response[Error | GitHubProjectLink]:
    """Connect a GitHub Project to this organisation.

     Two-way from the moment it is connected (owner ruling, 2026-09-03). The first sync runs inside this
    request, so the 201 already carries the project's fields — a connect that returned an empty board
    and left the customer waiting for the sweep would read as a broken connection.

    `auth_kind: app` stores only the **installation id**, which is public and appears in the customer's
    own install URL; nothing long-lived is at rest and an hour-long token is minted per use. `auth_kind:
    pat` writes the token straight to Vault and never echoes it.

    Args:
        body (GitHubProjectConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLink]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectConnect,
) -> Error | GitHubProjectLink | None:
    """Connect a GitHub Project to this organisation.

     Two-way from the moment it is connected (owner ruling, 2026-09-03). The first sync runs inside this
    request, so the 201 already carries the project's fields — a connect that returned an empty board
    and left the customer waiting for the sweep would read as a broken connection.

    `auth_kind: app` stores only the **installation id**, which is public and appears in the customer's
    own install URL; nothing long-lived is at rest and an hour-long token is minted per use. `auth_kind:
    pat` writes the token straight to Vault and never echoes it.

    Args:
        body (GitHubProjectConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLink
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
