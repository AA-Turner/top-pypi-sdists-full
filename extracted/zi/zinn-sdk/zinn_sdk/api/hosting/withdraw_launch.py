from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.launch import Launch
from ...models.launch_withdraw import LaunchWithdraw
from ...types import Response


def _get_kwargs(
    launch_id: UUID,
    *,
    body: LaunchWithdraw,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/launches/{launch_id}/withdraw".format(
            launch_id=quote(str(launch_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Launch | None:
    if response.status_code == 200:
        response_200 = Launch.from_dict(response.json())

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
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LaunchWithdraw,
) -> Response[Error | Launch]:
    """Withdraw a launch.

     Free until the check has begun; from then on it counts as one refusal. The caller sends back the
    `withdraw_effect` that was on the screen; when it changed meanwhile the answer is 409 and nothing is
    withdrawn. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (LaunchWithdraw):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Launch]
    """

    kwargs = _get_kwargs(
        launch_id=launch_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LaunchWithdraw,
) -> Error | Launch | None:
    """Withdraw a launch.

     Free until the check has begun; from then on it counts as one refusal. The caller sends back the
    `withdraw_effect` that was on the screen; when it changed meanwhile the answer is 409 and nothing is
    withdrawn. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (LaunchWithdraw):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Launch
    """

    return sync_detailed(
        launch_id=launch_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LaunchWithdraw,
) -> Response[Error | Launch]:
    """Withdraw a launch.

     Free until the check has begun; from then on it counts as one refusal. The caller sends back the
    `withdraw_effect` that was on the screen; when it changed meanwhile the answer is 409 and nothing is
    withdrawn. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (LaunchWithdraw):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Launch]
    """

    kwargs = _get_kwargs(
        launch_id=launch_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    launch_id: UUID,
    *,
    client: AuthenticatedClient,
    body: LaunchWithdraw,
) -> Error | Launch | None:
    """Withdraw a launch.

     Free until the check has begun; from then on it counts as one refusal. The caller sends back the
    `withdraw_effect` that was on the screen; when it changed meanwhile the answer is 409 and nothing is
    withdrawn. Needs `sites.create` for a site and `hosting.deploy.manage` for a Zinn® Deploy app.

    Args:
        launch_id (UUID):
        body (LaunchWithdraw):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Launch
    """

    return (
        await asyncio_detailed(
            launch_id=launch_id,
            client=client,
            body=body,
        )
    ).parsed
