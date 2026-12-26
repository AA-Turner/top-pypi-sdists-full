from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_container_code_response_200 import ListContainerCodeResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    path: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/code/tree".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListContainerCodeResponse200 | None:
    if response.status_code == 200:
        response_200 = ListContainerCodeResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListContainerCodeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Response[Error | ListContainerCodeResponse200]:
    """A folder of the app's repository on its branch (code editor).

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. Folders first, then
    files.

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerCodeResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Error | ListContainerCodeResponse200 | None:
    """A folder of the app's repository on its branch (code editor).

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. Folders first, then
    files.

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerCodeResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        path=path,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Response[Error | ListContainerCodeResponse200]:
    """A folder of the app's repository on its branch (code editor).

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. Folders first, then
    files.

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListContainerCodeResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Error | ListContainerCodeResponse200 | None:
    """A folder of the app's repository on its branch (code editor).

     Gated on `hosting.deploy.manage`. Reads the GitHub repository and branch of the app's latest build
    with the org's Zinn® Deploy GitHub App installation (or stored token); the token is never returned.
    409 `NO_REPO`: the app was not built from GitHub; 409 `STARTER_TEMPLATE`: the app runs one of our
    public starter templates (an offer to fork it, shown as info); 409 `NO_CONNECTION`: the org's
    connection holds no token for the repository (it may not be the customer's, e.g. our Node starter;
    the refusal names the fork path); 409 `NO_ACCESS`: GitHub refused the token. Folders first, then
    files.

    Args:
        app_id (UUID):
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListContainerCodeResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            path=path,
        )
    ).parsed
