from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.auth_o_auth_begin_request import AuthOAuthBeginRequest
from ...models.auth_o_auth_begin_response import AuthOAuthBeginResponse
from ...models.begin_auth_o_auth_forge import BeginAuthOAuthForge
from ...models.error import Error
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    forge: BeginAuthOAuthForge,
    *,
    body: AuthOAuthBeginRequest | Unset = UNSET,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/auth/oauth/{forge}/begin".format(forge=quote(str(forge), safe=""),),
    }

    
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> AuthOAuthBeginResponse | Error | None:
    if response.status_code == 200:
        response_200 = AuthOAuthBeginResponse.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())



        return response_429

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[AuthOAuthBeginResponse | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    forge: BeginAuthOAuthForge,
    *,
    client: AuthenticatedClient | Client,
    body: AuthOAuthBeginRequest | Unset = UNSET,

) -> Response[AuthOAuthBeginResponse | Error]:
    """ Start signing in with a connected forge account

     Unauthenticated, and never cached. Starts a sign-in with the account the
    owner linked for `forge` and allowed to sign in
    (`PUT /api/v1/connections/{forge}/sign-in`), and returns the forge's
    consent page. The browser goes there, and the forge sends it back to the
    connect callback, which finishes the sign-in.

    The answer sets `__Host-fd_login`, a ten-minute `HttpOnly`, `Secure`,
    `SameSite=Lax` cookie. Only the browser that holds it can finish this
    attempt, so a sign-in can't be started in one browser and completed in
    another. It needs a browser that accepts a `Secure` cookie: HTTPS, or
    localhost.

    A Forgejo sign-in with the connected account, on the connected instance,
    also replaces the connection's token pair with the one it was given,
    since Forgejo retires the earlier refresh token. A GitHub sign-in saves
    nothing.

    `next` is the page to open once signed in. It must be a path on this
    site: one `/` first, never `//` or a backslash, no control characters.
    Anything else is 400 `invalid_next`.

    A forge that isn't on offer, for any reason, answers the same 404
    `not_available`: not opted in, not linked, no client on this server, or
    the instance has no owner yet. The same list is on
    `GET /api/v1/auth/methods`. At most 100 sign-ins wait at once; past that
    the answer is 429 `rate_limited` with `Retry-After`. One client address
    holds at most 20 of them: its next one replaces its own oldest.

    Args:
        forge (BeginAuthOAuthForge):
        body (AuthOAuthBeginRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthOAuthBeginResponse | Error]
     """


    kwargs = _get_kwargs(
        forge=forge,
body=body,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    forge: BeginAuthOAuthForge,
    *,
    client: AuthenticatedClient | Client,
    body: AuthOAuthBeginRequest | Unset = UNSET,

) -> AuthOAuthBeginResponse | Error | None:
    """ Start signing in with a connected forge account

     Unauthenticated, and never cached. Starts a sign-in with the account the
    owner linked for `forge` and allowed to sign in
    (`PUT /api/v1/connections/{forge}/sign-in`), and returns the forge's
    consent page. The browser goes there, and the forge sends it back to the
    connect callback, which finishes the sign-in.

    The answer sets `__Host-fd_login`, a ten-minute `HttpOnly`, `Secure`,
    `SameSite=Lax` cookie. Only the browser that holds it can finish this
    attempt, so a sign-in can't be started in one browser and completed in
    another. It needs a browser that accepts a `Secure` cookie: HTTPS, or
    localhost.

    A Forgejo sign-in with the connected account, on the connected instance,
    also replaces the connection's token pair with the one it was given,
    since Forgejo retires the earlier refresh token. A GitHub sign-in saves
    nothing.

    `next` is the page to open once signed in. It must be a path on this
    site: one `/` first, never `//` or a backslash, no control characters.
    Anything else is 400 `invalid_next`.

    A forge that isn't on offer, for any reason, answers the same 404
    `not_available`: not opted in, not linked, no client on this server, or
    the instance has no owner yet. The same list is on
    `GET /api/v1/auth/methods`. At most 100 sign-ins wait at once; past that
    the answer is 429 `rate_limited` with `Retry-After`. One client address
    holds at most 20 of them: its next one replaces its own oldest.

    Args:
        forge (BeginAuthOAuthForge):
        body (AuthOAuthBeginRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthOAuthBeginResponse | Error
     """


    return sync_detailed(
        forge=forge,
client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    forge: BeginAuthOAuthForge,
    *,
    client: AuthenticatedClient | Client,
    body: AuthOAuthBeginRequest | Unset = UNSET,

) -> Response[AuthOAuthBeginResponse | Error]:
    """ Start signing in with a connected forge account

     Unauthenticated, and never cached. Starts a sign-in with the account the
    owner linked for `forge` and allowed to sign in
    (`PUT /api/v1/connections/{forge}/sign-in`), and returns the forge's
    consent page. The browser goes there, and the forge sends it back to the
    connect callback, which finishes the sign-in.

    The answer sets `__Host-fd_login`, a ten-minute `HttpOnly`, `Secure`,
    `SameSite=Lax` cookie. Only the browser that holds it can finish this
    attempt, so a sign-in can't be started in one browser and completed in
    another. It needs a browser that accepts a `Secure` cookie: HTTPS, or
    localhost.

    A Forgejo sign-in with the connected account, on the connected instance,
    also replaces the connection's token pair with the one it was given,
    since Forgejo retires the earlier refresh token. A GitHub sign-in saves
    nothing.

    `next` is the page to open once signed in. It must be a path on this
    site: one `/` first, never `//` or a backslash, no control characters.
    Anything else is 400 `invalid_next`.

    A forge that isn't on offer, for any reason, answers the same 404
    `not_available`: not opted in, not linked, no client on this server, or
    the instance has no owner yet. The same list is on
    `GET /api/v1/auth/methods`. At most 100 sign-ins wait at once; past that
    the answer is 429 `rate_limited` with `Retry-After`. One client address
    holds at most 20 of them: its next one replaces its own oldest.

    Args:
        forge (BeginAuthOAuthForge):
        body (AuthOAuthBeginRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthOAuthBeginResponse | Error]
     """


    kwargs = _get_kwargs(
        forge=forge,
body=body,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    forge: BeginAuthOAuthForge,
    *,
    client: AuthenticatedClient | Client,
    body: AuthOAuthBeginRequest | Unset = UNSET,

) -> AuthOAuthBeginResponse | Error | None:
    """ Start signing in with a connected forge account

     Unauthenticated, and never cached. Starts a sign-in with the account the
    owner linked for `forge` and allowed to sign in
    (`PUT /api/v1/connections/{forge}/sign-in`), and returns the forge's
    consent page. The browser goes there, and the forge sends it back to the
    connect callback, which finishes the sign-in.

    The answer sets `__Host-fd_login`, a ten-minute `HttpOnly`, `Secure`,
    `SameSite=Lax` cookie. Only the browser that holds it can finish this
    attempt, so a sign-in can't be started in one browser and completed in
    another. It needs a browser that accepts a `Secure` cookie: HTTPS, or
    localhost.

    A Forgejo sign-in with the connected account, on the connected instance,
    also replaces the connection's token pair with the one it was given,
    since Forgejo retires the earlier refresh token. A GitHub sign-in saves
    nothing.

    `next` is the page to open once signed in. It must be a path on this
    site: one `/` first, never `//` or a backslash, no control characters.
    Anything else is 400 `invalid_next`.

    A forge that isn't on offer, for any reason, answers the same 404
    `not_available`: not opted in, not linked, no client on this server, or
    the instance has no owner yet. The same list is on
    `GET /api/v1/auth/methods`. At most 100 sign-ins wait at once; past that
    the answer is 429 `rate_limited` with `Retry-After`. One client address
    holds at most 20 of them: its next one replaces its own oldest.

    Args:
        forge (BeginAuthOAuthForge):
        body (AuthOAuthBeginRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthOAuthBeginResponse | Error
     """


    return (await asyncio_detailed(
        forge=forge,
client=client,
body=body,

    )).parsed
