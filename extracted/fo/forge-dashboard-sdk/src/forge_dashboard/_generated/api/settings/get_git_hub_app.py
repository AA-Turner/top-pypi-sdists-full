from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.git_hub_app_status import GitHubAppStatus
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/connections/github/app",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | GitHubAppStatus | None:
    if response.status_code == 200:
        response_200 = GitHubAppStatus.from_dict(response.json())



        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | GitHubAppStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | GitHubAppStatus]:
    """ The GitHub App in effect

     Facts about the one GitHub App the board uses, never a verdict. It is
    the app saved in the board, or none (`app: null`). Nothing hardcodes an
    app.

    No secret is ever returned: not the client secret, the private key or
    the webhook secret.

    `app.active` is whether the running board reads with that app. A saved
    or removed app applies at once, with no restart: the reads, installation
    tokens and sign-ins after the change use the app now in effect, and
    nothing cached for the old one is used again. `active` is `false` for
    an app that is not in effect, such as a saved app whose secrets could
    not be opened.

    A saved app that can't be opened (the server has no `ENCRYPTION_KEY`,
    or another one than the key it was saved with) is not an error here:
    `savedUnreadable` is `true` and `app` is `null`.
    The board starts without the saved app. `DELETE` removes it, which
    recovers; so does setting the key it was saved with.

    `app.name` and `app.owner` were read when the app was saved, and are
    `""` when unknown. A client decides the wording and never reads an
    unknown as a no.
    `missingPermissions` lists each permission a saved app has less of
    than the board asks for, with the level it has (`none` or `read`).
    Optional ones (`workflows`, `vulnerability_alerts`,
    `secret_scanning_alerts`, `repository_advisories`, `security_events`, `deployments`) are listed with
    `optional: true`, and a client doesn't warn about them. `deployments`
    has two levels: `read` is listed while the app has none of it, and
    `write`, which only approving a waiting deployment needs (it also lets
    the app create deployments), only once `read` is granted. Tell them apart
    by `required`. An empty list
    means nothing is missing. It is `null` when permissions could not be
    checked because GitHub could not be asked.
    `webhook` says whether the board was asked to set the app's webhook, and whether that worked (see
    `GitHubApp.webhook`).

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppStatus]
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

) -> Error | GitHubAppStatus | None:
    """ The GitHub App in effect

     Facts about the one GitHub App the board uses, never a verdict. It is
    the app saved in the board, or none (`app: null`). Nothing hardcodes an
    app.

    No secret is ever returned: not the client secret, the private key or
    the webhook secret.

    `app.active` is whether the running board reads with that app. A saved
    or removed app applies at once, with no restart: the reads, installation
    tokens and sign-ins after the change use the app now in effect, and
    nothing cached for the old one is used again. `active` is `false` for
    an app that is not in effect, such as a saved app whose secrets could
    not be opened.

    A saved app that can't be opened (the server has no `ENCRYPTION_KEY`,
    or another one than the key it was saved with) is not an error here:
    `savedUnreadable` is `true` and `app` is `null`.
    The board starts without the saved app. `DELETE` removes it, which
    recovers; so does setting the key it was saved with.

    `app.name` and `app.owner` were read when the app was saved, and are
    `""` when unknown. A client decides the wording and never reads an
    unknown as a no.
    `missingPermissions` lists each permission a saved app has less of
    than the board asks for, with the level it has (`none` or `read`).
    Optional ones (`workflows`, `vulnerability_alerts`,
    `secret_scanning_alerts`, `repository_advisories`, `security_events`, `deployments`) are listed with
    `optional: true`, and a client doesn't warn about them. `deployments`
    has two levels: `read` is listed while the app has none of it, and
    `write`, which only approving a waiting deployment needs (it also lets
    the app create deployments), only once `read` is granted. Tell them apart
    by `required`. An empty list
    means nothing is missing. It is `null` when permissions could not be
    checked because GitHub could not be asked.
    `webhook` says whether the board was asked to set the app's webhook, and whether that worked (see
    `GitHubApp.webhook`).

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppStatus
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | GitHubAppStatus]:
    """ The GitHub App in effect

     Facts about the one GitHub App the board uses, never a verdict. It is
    the app saved in the board, or none (`app: null`). Nothing hardcodes an
    app.

    No secret is ever returned: not the client secret, the private key or
    the webhook secret.

    `app.active` is whether the running board reads with that app. A saved
    or removed app applies at once, with no restart: the reads, installation
    tokens and sign-ins after the change use the app now in effect, and
    nothing cached for the old one is used again. `active` is `false` for
    an app that is not in effect, such as a saved app whose secrets could
    not be opened.

    A saved app that can't be opened (the server has no `ENCRYPTION_KEY`,
    or another one than the key it was saved with) is not an error here:
    `savedUnreadable` is `true` and `app` is `null`.
    The board starts without the saved app. `DELETE` removes it, which
    recovers; so does setting the key it was saved with.

    `app.name` and `app.owner` were read when the app was saved, and are
    `""` when unknown. A client decides the wording and never reads an
    unknown as a no.
    `missingPermissions` lists each permission a saved app has less of
    than the board asks for, with the level it has (`none` or `read`).
    Optional ones (`workflows`, `vulnerability_alerts`,
    `secret_scanning_alerts`, `repository_advisories`, `security_events`, `deployments`) are listed with
    `optional: true`, and a client doesn't warn about them. `deployments`
    has two levels: `read` is listed while the app has none of it, and
    `write`, which only approving a waiting deployment needs (it also lets
    the app create deployments), only once `read` is granted. Tell them apart
    by `required`. An empty list
    means nothing is missing. It is `null` when permissions could not be
    checked because GitHub could not be asked.
    `webhook` says whether the board was asked to set the app's webhook, and whether that worked (see
    `GitHubApp.webhook`).

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppStatus]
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

) -> Error | GitHubAppStatus | None:
    """ The GitHub App in effect

     Facts about the one GitHub App the board uses, never a verdict. It is
    the app saved in the board, or none (`app: null`). Nothing hardcodes an
    app.

    No secret is ever returned: not the client secret, the private key or
    the webhook secret.

    `app.active` is whether the running board reads with that app. A saved
    or removed app applies at once, with no restart: the reads, installation
    tokens and sign-ins after the change use the app now in effect, and
    nothing cached for the old one is used again. `active` is `false` for
    an app that is not in effect, such as a saved app whose secrets could
    not be opened.

    A saved app that can't be opened (the server has no `ENCRYPTION_KEY`,
    or another one than the key it was saved with) is not an error here:
    `savedUnreadable` is `true` and `app` is `null`.
    The board starts without the saved app. `DELETE` removes it, which
    recovers; so does setting the key it was saved with.

    `app.name` and `app.owner` were read when the app was saved, and are
    `""` when unknown. A client decides the wording and never reads an
    unknown as a no.
    `missingPermissions` lists each permission a saved app has less of
    than the board asks for, with the level it has (`none` or `read`).
    Optional ones (`workflows`, `vulnerability_alerts`,
    `secret_scanning_alerts`, `repository_advisories`, `security_events`, `deployments`) are listed with
    `optional: true`, and a client doesn't warn about them. `deployments`
    has two levels: `read` is listed while the app has none of it, and
    `write`, which only approving a waiting deployment needs (it also lets
    the app create deployments), only once `read` is granted. Tell them apart
    by `required`. An empty list
    means nothing is missing. It is `null` when permissions could not be
    checked because GitHub could not be asked.
    `webhook` says whether the board was asked to set the app's webhook, and whether that worked (see
    `GitHubApp.webhook`).

    A signed-in browser session only: a personal API token is refused
    with 403.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppStatus
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
