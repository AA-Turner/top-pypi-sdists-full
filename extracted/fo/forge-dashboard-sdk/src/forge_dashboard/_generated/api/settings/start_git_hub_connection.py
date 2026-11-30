from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.connection_authorize_response import ConnectionAuthorizeResponse
from ...models.error import Error
from ...models.start_git_hub_connection_request import StartGitHubConnectionRequest
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    body: StartGitHubConnectionRequest | Unset = UNSET,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/connections/github",
    }

    
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ConnectionAuthorizeResponse | Error | None:
    if response.status_code == 200:
        response_200 = ConnectionAuthorizeResponse.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ConnectionAuthorizeResponse | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: StartGitHubConnectionRequest | Unset = UNSET,

) -> Response[ConnectionAuthorizeResponse | Error]:
    """ Start linking a GitHub account through the GitHub App

     Begins the GitHub App's user authorization flow with PKCE (S256) and
    returns GitHub's consent page URL. The browser goes there; GitHub sends
    it back to `GET /api/v1/connections/github/callback`. The token is a
    user-to-server token: it expires and its refresh token rotates, and its
    reach is whatever the App and the account's installations allow. With
    an account already connected, this signs in over that link, with no
    disconnect first. The existing link stays until the callback has stored
    the new one, so an attempt that is denied, abandoned or fails changes
    nothing here. Needs `GITHUB_APP_CLIENT_ID` and
    `GITHUB_APP_CLIENT_SECRET` on the server; see
    `SettingsResponse.githubOAuthConfigured`. `returnTo` says which page
    the callback sends the browser back to (`SignInReturnTo`). The body is
    optional.

    Args:
        body (StartGitHubConnectionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionAuthorizeResponse | Error]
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
    body: StartGitHubConnectionRequest | Unset = UNSET,

) -> ConnectionAuthorizeResponse | Error | None:
    """ Start linking a GitHub account through the GitHub App

     Begins the GitHub App's user authorization flow with PKCE (S256) and
    returns GitHub's consent page URL. The browser goes there; GitHub sends
    it back to `GET /api/v1/connections/github/callback`. The token is a
    user-to-server token: it expires and its refresh token rotates, and its
    reach is whatever the App and the account's installations allow. With
    an account already connected, this signs in over that link, with no
    disconnect first. The existing link stays until the callback has stored
    the new one, so an attempt that is denied, abandoned or fails changes
    nothing here. Needs `GITHUB_APP_CLIENT_ID` and
    `GITHUB_APP_CLIENT_SECRET` on the server; see
    `SettingsResponse.githubOAuthConfigured`. `returnTo` says which page
    the callback sends the browser back to (`SignInReturnTo`). The body is
    optional.

    Args:
        body (StartGitHubConnectionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionAuthorizeResponse | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: StartGitHubConnectionRequest | Unset = UNSET,

) -> Response[ConnectionAuthorizeResponse | Error]:
    """ Start linking a GitHub account through the GitHub App

     Begins the GitHub App's user authorization flow with PKCE (S256) and
    returns GitHub's consent page URL. The browser goes there; GitHub sends
    it back to `GET /api/v1/connections/github/callback`. The token is a
    user-to-server token: it expires and its refresh token rotates, and its
    reach is whatever the App and the account's installations allow. With
    an account already connected, this signs in over that link, with no
    disconnect first. The existing link stays until the callback has stored
    the new one, so an attempt that is denied, abandoned or fails changes
    nothing here. Needs `GITHUB_APP_CLIENT_ID` and
    `GITHUB_APP_CLIENT_SECRET` on the server; see
    `SettingsResponse.githubOAuthConfigured`. `returnTo` says which page
    the callback sends the browser back to (`SignInReturnTo`). The body is
    optional.

    Args:
        body (StartGitHubConnectionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectionAuthorizeResponse | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    body: StartGitHubConnectionRequest | Unset = UNSET,

) -> ConnectionAuthorizeResponse | Error | None:
    """ Start linking a GitHub account through the GitHub App

     Begins the GitHub App's user authorization flow with PKCE (S256) and
    returns GitHub's consent page URL. The browser goes there; GitHub sends
    it back to `GET /api/v1/connections/github/callback`. The token is a
    user-to-server token: it expires and its refresh token rotates, and its
    reach is whatever the App and the account's installations allow. With
    an account already connected, this signs in over that link, with no
    disconnect first. The existing link stays until the callback has stored
    the new one, so an attempt that is denied, abandoned or fails changes
    nothing here. Needs `GITHUB_APP_CLIENT_ID` and
    `GITHUB_APP_CLIENT_SECRET` on the server; see
    `SettingsResponse.githubOAuthConfigured`. `returnTo` says which page
    the callback sends the browser back to (`SignInReturnTo`). The body is
    optional.

    Args:
        body (StartGitHubConnectionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectionAuthorizeResponse | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
