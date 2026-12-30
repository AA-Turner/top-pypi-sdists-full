# Python internals
from http import HTTPStatus
from typing import Any

# Other libraries
import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.me_response import MeResponse
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/me",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | MeResponse | None:
    if response.status_code == 200:
        response_200 = MeResponse.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ErrorResponse | MeResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ErrorResponse | MeResponse]:
    """GetMe

    Gets your user profile and organization memberships. `primary_organization` is where new
    workspaces are created by default; `latest_organization` and `latest_workspace` are the ones
    you used last. Workspaces are listed per organization by `get_organization_me`.

    Each call also accepts your pending invites and creates your playground workspace in any
    organization that lacks one. On the first call for a user who has no organization yet, it
    creates a personal organization and a playground workspace, so a freshly authenticated user
    always gets a 200.

    Requires a personal API key or a user login; a workspace API key answers 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | MeResponse]
    """
    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> ErrorResponse | MeResponse | None:
    """GetMe

    Gets your user profile and organization memberships. `primary_organization` is where new
    workspaces are created by default; `latest_organization` and `latest_workspace` are the ones
    you used last. Workspaces are listed per organization by `get_organization_me`.

    Each call also accepts your pending invites and creates your playground workspace in any
    organization that lacks one. On the first call for a user who has no organization yet, it
    creates a personal organization and a playground workspace, so a freshly authenticated user
    always gets a 200.

    Requires a personal API key or a user login; a workspace API key answers 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | MeResponse
    """
    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ErrorResponse | MeResponse]:
    """GetMe

    Gets your user profile and organization memberships. `primary_organization` is where new
    workspaces are created by default; `latest_organization` and `latest_workspace` are the ones
    you used last. Workspaces are listed per organization by `get_organization_me`.

    Each call also accepts your pending invites and creates your playground workspace in any
    organization that lacks one. On the first call for a user who has no organization yet, it
    creates a personal organization and a playground workspace, so a freshly authenticated user
    always gets a 200.

    Requires a personal API key or a user login; a workspace API key answers 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | MeResponse]
    """
    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> ErrorResponse | MeResponse | None:
    """GetMe

    Gets your user profile and organization memberships. `primary_organization` is where new
    workspaces are created by default; `latest_organization` and `latest_workspace` are the ones
    you used last. Workspaces are listed per organization by `get_organization_me`.

    Each call also accepts your pending invites and creates your playground workspace in any
    organization that lacks one. On the first call for a user who has no organization yet, it
    creates a personal organization and a playground workspace, so a freshly authenticated user
    always gets a 200.

    Requires a personal API key or a user login; a workspace API key answers 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | MeResponse
    """
    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
