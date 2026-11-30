from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.connection_authorize_response import ConnectionAuthorizeResponse
from ...models.error import Error
from ...models.start_forgejo_connection_request import StartForgejoConnectionRequest
from typing import cast



def _get_kwargs(
    *,
    body: StartForgejoConnectionRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/connections/forgejo",
    }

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
    body: StartForgejoConnectionRequest,

) -> Response[ConnectionAuthorizeResponse | Error]:
    """ Start linking a Forgejo account with OAuth

     Begins the authorization code flow with PKCE (RFC 9700) against the
    given Forgejo instance and returns the instance's consent page URL.
    The browser goes there; Forgejo sends it back to
    `GET /api/v1/connections/forgejo/callback`. With an account already
    connected, this signs in over that link, with no disconnect first. The
    existing link stays as it is until the callback has stored the new one,
    so an attempt that is denied, abandoned or fails changes nothing here.
    Forgejo is another matter: by default it retires a client's refresh
    token when it issues that client a new one, so an attempt that fails
    after the consent was approved can leave the old link working only
    until its access token expires. Sign in again then.
    An attempt may name another instance, and the link moves there when it
    finishes, deleting the Forgejo choices made per repository (armed
    auto-merges and queued actions included). Saving another `forgejoUrl`
    does the same. `PUT /api/v1/settings` still refuses to change `forgejoUrl`
    while an account is connected. Replaces pasting a Forgejo token. The
    owner creates a public OAuth client on their own instance
    and names its Client ID in `clientId`: no secret, PKCE only, scopes
    asked for explicitly (`SetupForgejo.scopes`). A server that has
    `FORGEJO_OAUTH_CLIENT_ID` and `FORGEJO_OAUTH_CLIENT_SECRET` set uses
    that client when `clientId` is omitted; see
    `SettingsResponse.forgejoOAuthConfigured`. When the connected link was
    made with a `clientId` and `instanceUrl` is that link's instance,
    omitting `clientId` reuses the stored one. It is never reused for
    another instance. `returnTo` says which page the callback sends the
    browser back to (`SignInReturnTo`).

    Args:
        body (StartForgejoConnectionRequest):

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
    body: StartForgejoConnectionRequest,

) -> ConnectionAuthorizeResponse | Error | None:
    """ Start linking a Forgejo account with OAuth

     Begins the authorization code flow with PKCE (RFC 9700) against the
    given Forgejo instance and returns the instance's consent page URL.
    The browser goes there; Forgejo sends it back to
    `GET /api/v1/connections/forgejo/callback`. With an account already
    connected, this signs in over that link, with no disconnect first. The
    existing link stays as it is until the callback has stored the new one,
    so an attempt that is denied, abandoned or fails changes nothing here.
    Forgejo is another matter: by default it retires a client's refresh
    token when it issues that client a new one, so an attempt that fails
    after the consent was approved can leave the old link working only
    until its access token expires. Sign in again then.
    An attempt may name another instance, and the link moves there when it
    finishes, deleting the Forgejo choices made per repository (armed
    auto-merges and queued actions included). Saving another `forgejoUrl`
    does the same. `PUT /api/v1/settings` still refuses to change `forgejoUrl`
    while an account is connected. Replaces pasting a Forgejo token. The
    owner creates a public OAuth client on their own instance
    and names its Client ID in `clientId`: no secret, PKCE only, scopes
    asked for explicitly (`SetupForgejo.scopes`). A server that has
    `FORGEJO_OAUTH_CLIENT_ID` and `FORGEJO_OAUTH_CLIENT_SECRET` set uses
    that client when `clientId` is omitted; see
    `SettingsResponse.forgejoOAuthConfigured`. When the connected link was
    made with a `clientId` and `instanceUrl` is that link's instance,
    omitting `clientId` reuses the stored one. It is never reused for
    another instance. `returnTo` says which page the callback sends the
    browser back to (`SignInReturnTo`).

    Args:
        body (StartForgejoConnectionRequest):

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
    body: StartForgejoConnectionRequest,

) -> Response[ConnectionAuthorizeResponse | Error]:
    """ Start linking a Forgejo account with OAuth

     Begins the authorization code flow with PKCE (RFC 9700) against the
    given Forgejo instance and returns the instance's consent page URL.
    The browser goes there; Forgejo sends it back to
    `GET /api/v1/connections/forgejo/callback`. With an account already
    connected, this signs in over that link, with no disconnect first. The
    existing link stays as it is until the callback has stored the new one,
    so an attempt that is denied, abandoned or fails changes nothing here.
    Forgejo is another matter: by default it retires a client's refresh
    token when it issues that client a new one, so an attempt that fails
    after the consent was approved can leave the old link working only
    until its access token expires. Sign in again then.
    An attempt may name another instance, and the link moves there when it
    finishes, deleting the Forgejo choices made per repository (armed
    auto-merges and queued actions included). Saving another `forgejoUrl`
    does the same. `PUT /api/v1/settings` still refuses to change `forgejoUrl`
    while an account is connected. Replaces pasting a Forgejo token. The
    owner creates a public OAuth client on their own instance
    and names its Client ID in `clientId`: no secret, PKCE only, scopes
    asked for explicitly (`SetupForgejo.scopes`). A server that has
    `FORGEJO_OAUTH_CLIENT_ID` and `FORGEJO_OAUTH_CLIENT_SECRET` set uses
    that client when `clientId` is omitted; see
    `SettingsResponse.forgejoOAuthConfigured`. When the connected link was
    made with a `clientId` and `instanceUrl` is that link's instance,
    omitting `clientId` reuses the stored one. It is never reused for
    another instance. `returnTo` says which page the callback sends the
    browser back to (`SignInReturnTo`).

    Args:
        body (StartForgejoConnectionRequest):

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
    body: StartForgejoConnectionRequest,

) -> ConnectionAuthorizeResponse | Error | None:
    """ Start linking a Forgejo account with OAuth

     Begins the authorization code flow with PKCE (RFC 9700) against the
    given Forgejo instance and returns the instance's consent page URL.
    The browser goes there; Forgejo sends it back to
    `GET /api/v1/connections/forgejo/callback`. With an account already
    connected, this signs in over that link, with no disconnect first. The
    existing link stays as it is until the callback has stored the new one,
    so an attempt that is denied, abandoned or fails changes nothing here.
    Forgejo is another matter: by default it retires a client's refresh
    token when it issues that client a new one, so an attempt that fails
    after the consent was approved can leave the old link working only
    until its access token expires. Sign in again then.
    An attempt may name another instance, and the link moves there when it
    finishes, deleting the Forgejo choices made per repository (armed
    auto-merges and queued actions included). Saving another `forgejoUrl`
    does the same. `PUT /api/v1/settings` still refuses to change `forgejoUrl`
    while an account is connected. Replaces pasting a Forgejo token. The
    owner creates a public OAuth client on their own instance
    and names its Client ID in `clientId`: no secret, PKCE only, scopes
    asked for explicitly (`SetupForgejo.scopes`). A server that has
    `FORGEJO_OAUTH_CLIENT_ID` and `FORGEJO_OAUTH_CLIENT_SECRET` set uses
    that client when `clientId` is omitted; see
    `SettingsResponse.forgejoOAuthConfigured`. When the connected link was
    made with a `clientId` and `instanceUrl` is that link's instance,
    omitting `clientId` reuses the stored one. It is never reused for
    another instance. `returnTo` says which page the callback sends the
    browser back to (`SignInReturnTo`).

    Args:
        body (StartForgejoConnectionRequest):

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
