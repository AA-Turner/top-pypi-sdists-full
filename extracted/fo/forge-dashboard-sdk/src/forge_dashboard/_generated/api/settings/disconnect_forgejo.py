from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/api/v1/connections/forgejo",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Any | Error]:
    """ Unlink the Forgejo account

     Removes everything saved for Forgejo: the token pair, the client ID, a
    pasted token, the account name and the instance address. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading Forgejo at once, and a pending sign-in can no longer finish.
    GitHub, the webhook token and secret, and the choices made per
    repository stay. The Forgejo ones are deleted if a different instance is
    saved later. Forgejo has no token revocation endpoint, so the grant
    stays at the instance until it is removed under Settings, Applications,
    Authorized OAuth2 Applications. Webhooks registered there stay too.
    Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,

) -> Any | Error | None:
    """ Unlink the Forgejo account

     Removes everything saved for Forgejo: the token pair, the client ID, a
    pasted token, the account name and the instance address. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading Forgejo at once, and a pending sign-in can no longer finish.
    GitHub, the webhook token and secret, and the choices made per
    repository stay. The Forgejo ones are deleted if a different instance is
    saved later. Forgejo has no token revocation endpoint, so the grant
    stays at the instance until it is removed under Settings, Applications,
    Authorized OAuth2 Applications. Webhooks registered there stay too.
    Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Any | Error]:
    """ Unlink the Forgejo account

     Removes everything saved for Forgejo: the token pair, the client ID, a
    pasted token, the account name and the instance address. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading Forgejo at once, and a pending sign-in can no longer finish.
    GitHub, the webhook token and secret, and the choices made per
    repository stay. The Forgejo ones are deleted if a different instance is
    saved later. Forgejo has no token revocation endpoint, so the grant
    stays at the instance until it is removed under Settings, Applications,
    Authorized OAuth2 Applications. Webhooks registered there stay too.
    Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,

) -> Any | Error | None:
    """ Unlink the Forgejo account

     Removes everything saved for Forgejo: the token pair, the client ID, a
    pasted token, the account name and the instance address. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading Forgejo at once, and a pending sign-in can no longer finish.
    GitHub, the webhook token and secret, and the choices made per
    repository stay. The Forgejo ones are deleted if a different instance is
    saved later. Forgejo has no token revocation endpoint, so the grant
    stays at the instance until it is removed under Settings, Applications,
    Authorized OAuth2 Applications. Webhooks registered there stay too.
    Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
