from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.auth_methods import AuthMethods
from ...models.error import Error
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/auth/methods",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> AuthMethods | Error | None:
    if response.status_code == 200:
        response_200 = AuthMethods.from_dict(response.json())



        return response_200

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[AuthMethods | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,

) -> Response[AuthMethods | Error]:
    """ Which ways of signing in the login page can offer

     Unauthenticated, and never cached (`Cache-Control: no-store`), because
    the answer changes the moment a passkey is registered or a forge is
    linked. `passkey` is true while the owner holds a passkey.
    `registrationOpen` is the same fact as `open` on
    GET /api/v1/auth/registration-status, so both it and `passkey` are
    false for an owner with no passkey left. While registration is open,
    `oauth` is empty: a forge sign-in must never stand in for the first
    passkey.

    `oauth` lists the forges the owner can sign in with: linked, with the
    account recorded, and opted in to sign-in
    (`PUT /api/v1/connections/{forge}/sign-in`, off by default). It carries
    no host, login or account id, only what the page needs to draw a button.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthMethods | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient | Client,

) -> AuthMethods | Error | None:
    """ Which ways of signing in the login page can offer

     Unauthenticated, and never cached (`Cache-Control: no-store`), because
    the answer changes the moment a passkey is registered or a forge is
    linked. `passkey` is true while the owner holds a passkey.
    `registrationOpen` is the same fact as `open` on
    GET /api/v1/auth/registration-status, so both it and `passkey` are
    false for an owner with no passkey left. While registration is open,
    `oauth` is empty: a forge sign-in must never stand in for the first
    passkey.

    `oauth` lists the forges the owner can sign in with: linked, with the
    account recorded, and opted in to sign-in
    (`PUT /api/v1/connections/{forge}/sign-in`, off by default). It carries
    no host, login or account id, only what the page needs to draw a button.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthMethods | Error
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,

) -> Response[AuthMethods | Error]:
    """ Which ways of signing in the login page can offer

     Unauthenticated, and never cached (`Cache-Control: no-store`), because
    the answer changes the moment a passkey is registered or a forge is
    linked. `passkey` is true while the owner holds a passkey.
    `registrationOpen` is the same fact as `open` on
    GET /api/v1/auth/registration-status, so both it and `passkey` are
    false for an owner with no passkey left. While registration is open,
    `oauth` is empty: a forge sign-in must never stand in for the first
    passkey.

    `oauth` lists the forges the owner can sign in with: linked, with the
    account recorded, and opted in to sign-in
    (`PUT /api/v1/connections/{forge}/sign-in`, off by default). It carries
    no host, login or account id, only what the page needs to draw a button.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AuthMethods | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient | Client,

) -> AuthMethods | Error | None:
    """ Which ways of signing in the login page can offer

     Unauthenticated, and never cached (`Cache-Control: no-store`), because
    the answer changes the moment a passkey is registered or a forge is
    linked. `passkey` is true while the owner holds a passkey.
    `registrationOpen` is the same fact as `open` on
    GET /api/v1/auth/registration-status, so both it and `passkey` are
    false for an owner with no passkey left. While registration is open,
    `oauth` is empty: a forge sign-in must never stand in for the first
    passkey.

    `oauth` lists the forges the owner can sign in with: linked, with the
    account recorded, and opted in to sign-in
    (`PUT /api/v1/connections/{forge}/sign-in`, off by default). It carries
    no host, login or account id, only what the page needs to draw a button.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AuthMethods | Error
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
