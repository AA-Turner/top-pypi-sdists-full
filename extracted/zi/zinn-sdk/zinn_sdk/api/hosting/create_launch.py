from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.launch import Launch
from ...models.launch_create import LaunchCreate
from ...types import Response


def _get_kwargs(
    *,
    body: LaunchCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/launches",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Launch | None:
    if response.status_code == 201:
        response_201 = Launch.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Launch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: LaunchCreate,
) -> Response[Error | Launch]:
    """Start a launch as a draft.

     The site is read in the background to fill the form in; ask again while `facts_state` is `reading`.
    Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        body (LaunchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Launch]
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
    body: LaunchCreate,
) -> Error | Launch | None:
    """Start a launch as a draft.

     The site is read in the background to fill the form in; ask again while `facts_state` is `reading`.
    Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        body (LaunchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Launch
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: LaunchCreate,
) -> Response[Error | Launch]:
    """Start a launch as a draft.

     The site is read in the background to fill the form in; ask again while `facts_state` is `reading`.
    Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        body (LaunchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Launch]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: LaunchCreate,
) -> Error | Launch | None:
    """Start a launch as a draft.

     The site is read in the background to fill the form in; ask again while `facts_state` is `reading`.
    Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        body (LaunchCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Launch
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
