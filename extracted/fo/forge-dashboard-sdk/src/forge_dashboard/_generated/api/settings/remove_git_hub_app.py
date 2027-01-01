from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.git_hub_app_change import GitHubAppChange
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/api/v1/connections/github/app",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | GitHubAppChange | None:
    if response.status_code == 200:
        response_200 = GitHubAppChange.from_dict(response.json())



        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())



        return response_409

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())



        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | GitHubAppChange]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | GitHubAppChange]:
    """ Remove the app saved in the board

     Forgets the saved app with its client secret, private key and webhook
    secret, which leaves no app. With no saved app it changes nothing and
    answers 200 the same way. Nothing is deleted or uninstalled on GitHub.

    The answer is `GitHubAppChange`, and the app it reports is in effect
    already: no restart. The linked GitHub sign-in and the installations
    belonged to that app and are removed together with it, in one step, also
    when the saved app could not be read. `signInRemoved` is `true` when a
    sign-in was linked and is now gone. `revoked` says whether GitHub
    confirmed revoking the sign-in's grant (`false` when it refused or
    could not be reached, so the grant may still be live and is worth
    checking on GitHub; `null` when no revocation was tried: there was no
    sign-in, or no app in effect to revoke it as).

    Refused with 409 while that sign-in is the only way in.

    A 500 means the change may already be applied: the app and its
    grants can be gone while a later step, such as rebuilding the
    sources, failed. Send the same request again; a repeat is safe, but
    it may report `signInRemoved: false` and `revoked: null`, since the
    first attempt already removed the sign-in. If a revocation succeeded
    and the store then failed, the repeat revokes again with a token
    GitHub no longer knows and answers `revoked: false`. The answer errs
    on the cautious side: check the grant on GitHub.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppChange]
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

) -> Error | GitHubAppChange | None:
    """ Remove the app saved in the board

     Forgets the saved app with its client secret, private key and webhook
    secret, which leaves no app. With no saved app it changes nothing and
    answers 200 the same way. Nothing is deleted or uninstalled on GitHub.

    The answer is `GitHubAppChange`, and the app it reports is in effect
    already: no restart. The linked GitHub sign-in and the installations
    belonged to that app and are removed together with it, in one step, also
    when the saved app could not be read. `signInRemoved` is `true` when a
    sign-in was linked and is now gone. `revoked` says whether GitHub
    confirmed revoking the sign-in's grant (`false` when it refused or
    could not be reached, so the grant may still be live and is worth
    checking on GitHub; `null` when no revocation was tried: there was no
    sign-in, or no app in effect to revoke it as).

    Refused with 409 while that sign-in is the only way in.

    A 500 means the change may already be applied: the app and its
    grants can be gone while a later step, such as rebuilding the
    sources, failed. Send the same request again; a repeat is safe, but
    it may report `signInRemoved: false` and `revoked: null`, since the
    first attempt already removed the sign-in. If a revocation succeeded
    and the store then failed, the repeat revokes again with a token
    GitHub no longer knows and answers `revoked: false`. The answer errs
    on the cautious side: check the grant on GitHub.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppChange
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | GitHubAppChange]:
    """ Remove the app saved in the board

     Forgets the saved app with its client secret, private key and webhook
    secret, which leaves no app. With no saved app it changes nothing and
    answers 200 the same way. Nothing is deleted or uninstalled on GitHub.

    The answer is `GitHubAppChange`, and the app it reports is in effect
    already: no restart. The linked GitHub sign-in and the installations
    belonged to that app and are removed together with it, in one step, also
    when the saved app could not be read. `signInRemoved` is `true` when a
    sign-in was linked and is now gone. `revoked` says whether GitHub
    confirmed revoking the sign-in's grant (`false` when it refused or
    could not be reached, so the grant may still be live and is worth
    checking on GitHub; `null` when no revocation was tried: there was no
    sign-in, or no app in effect to revoke it as).

    Refused with 409 while that sign-in is the only way in.

    A 500 means the change may already be applied: the app and its
    grants can be gone while a later step, such as rebuilding the
    sources, failed. Send the same request again; a repeat is safe, but
    it may report `signInRemoved: false` and `revoked: null`, since the
    first attempt already removed the sign-in. If a revocation succeeded
    and the store then failed, the repeat revokes again with a token
    GitHub no longer knows and answers `revoked: false`. The answer errs
    on the cautious side: check the grant on GitHub.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppChange]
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

) -> Error | GitHubAppChange | None:
    """ Remove the app saved in the board

     Forgets the saved app with its client secret, private key and webhook
    secret, which leaves no app. With no saved app it changes nothing and
    answers 200 the same way. Nothing is deleted or uninstalled on GitHub.

    The answer is `GitHubAppChange`, and the app it reports is in effect
    already: no restart. The linked GitHub sign-in and the installations
    belonged to that app and are removed together with it, in one step, also
    when the saved app could not be read. `signInRemoved` is `true` when a
    sign-in was linked and is now gone. `revoked` says whether GitHub
    confirmed revoking the sign-in's grant (`false` when it refused or
    could not be reached, so the grant may still be live and is worth
    checking on GitHub; `null` when no revocation was tried: there was no
    sign-in, or no app in effect to revoke it as).

    Refused with 409 while that sign-in is the only way in.

    A 500 means the change may already be applied: the app and its
    grants can be gone while a later step, such as rebuilding the
    sources, failed. Send the same request again; a repeat is safe, but
    it may report `signInRemoved: false` and `revoked: null`, since the
    first attempt already removed the sign-in. If a revocation succeeded
    and the store then failed, the repeat revokes again with a token
    GitHub no longer knows and answers `revoked: false`. The answer errs
    on the cautious side: check the grant on GitHub.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppChange
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
