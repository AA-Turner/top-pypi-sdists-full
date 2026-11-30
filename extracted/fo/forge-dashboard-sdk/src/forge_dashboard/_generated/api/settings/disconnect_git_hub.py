from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.disconnect_git_hub_response_200 import DisconnectGitHubResponse200
from ...models.error import Error
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/api/v1/connections/github",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | DisconnectGitHubResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DisconnectGitHubResponse200.from_dict(response.json())



        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | DisconnectGitHubResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Any | DisconnectGitHubResponse200 | Error]:
    """ Unlink the GitHub account

     Asks GitHub to revoke the App's grant for the linked user, if there is
    one (the access and refresh token both stop working), then removes
    everything saved for GitHub: the token pair, every GitHub App
    installation, a personal access token and the username. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading GitHub at once, and a pending sign-in can no longer finish. If
    GitHub is unreachable or refuses the revocation, everything is removed
    all the same and the answer is 200 with `revoked: false`; nothing is
    retried. Forgejo, the webhook token and secret, and the choices made per
    repository stay. The App stays installed on GitHub and webhooks
    registered there stay too. Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DisconnectGitHubResponse200 | Error]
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

) -> Any | DisconnectGitHubResponse200 | Error | None:
    """ Unlink the GitHub account

     Asks GitHub to revoke the App's grant for the linked user, if there is
    one (the access and refresh token both stop working), then removes
    everything saved for GitHub: the token pair, every GitHub App
    installation, a personal access token and the username. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading GitHub at once, and a pending sign-in can no longer finish. If
    GitHub is unreachable or refuses the revocation, everything is removed
    all the same and the answer is 200 with `revoked: false`; nothing is
    retried. Forgejo, the webhook token and secret, and the choices made per
    repository stay. The App stays installed on GitHub and webhooks
    registered there stay too. Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DisconnectGitHubResponse200 | Error
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Any | DisconnectGitHubResponse200 | Error]:
    """ Unlink the GitHub account

     Asks GitHub to revoke the App's grant for the linked user, if there is
    one (the access and refresh token both stop working), then removes
    everything saved for GitHub: the token pair, every GitHub App
    installation, a personal access token and the username. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading GitHub at once, and a pending sign-in can no longer finish. If
    GitHub is unreachable or refuses the revocation, everything is removed
    all the same and the answer is 200 with `revoked: false`; nothing is
    retried. Forgejo, the webhook token and secret, and the choices made per
    repository stay. The App stays installed on GitHub and webhooks
    registered there stay too. Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DisconnectGitHubResponse200 | Error]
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

) -> Any | DisconnectGitHubResponse200 | Error | None:
    """ Unlink the GitHub account

     Asks GitHub to revoke the App's grant for the linked user, if there is
    one (the access and refresh token both stop working), then removes
    everything saved for GitHub: the token pair, every GitHub App
    installation, a personal access token and the username. There is no
    fallback, and it works with or without a sign-in. The dashboard stops
    reading GitHub at once, and a pending sign-in can no longer finish. If
    GitHub is unreachable or refuses the revocation, everything is removed
    all the same and the answer is 200 with `revoked: false`; nothing is
    retried. Forgejo, the webhook token and secret, and the choices made per
    repository stay. The App stays installed on GitHub and webhooks
    registered there stay too. Passkey sign-in is unaffected.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DisconnectGitHubResponse200 | Error
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
