from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_app_signin_step_action import PostAppSigninStepAction
from ...types import Response


def _get_kwargs(
    action: PostAppSigninStepAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/app-signin/{action}".format(
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    action: PostAppSigninStepAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | str]:
    """A step of the sign-in of an app's visitors.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        action (PostAppSigninStepAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    action: PostAppSigninStepAction,
    *,
    client: AuthenticatedClient | Client,
) -> Any | str | None:
    """A step of the sign-in of an app's visitors.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        action (PostAppSigninStepAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return sync_detailed(
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    action: PostAppSigninStepAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | str]:
    """A step of the sign-in of an app's visitors.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        action (PostAppSigninStepAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | str]
    """

    kwargs = _get_kwargs(
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    action: PostAppSigninStepAction,
    *,
    client: AuthenticatedClient | Client,
) -> Any | str | None:
    """A step of the sign-in of an app's visitors.

     Answers our own relay only, which serves `/_zinn/*` on the app's address; every other caller gets
    404. Not for API clients.

    Args:
        action (PostAppSigninStepAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | str
    """

    return (
        await asyncio_detailed(
            action=action,
            client=client,
        )
    ).parsed
