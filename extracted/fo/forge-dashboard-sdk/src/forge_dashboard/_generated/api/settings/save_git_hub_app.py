from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.git_hub_app_change import GitHubAppChange
from ...models.git_hub_app_input import GitHubAppInput
from typing import cast



def _get_kwargs(
    *,
    body: GitHubAppInput,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/api/v1/connections/github/app",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | GitHubAppChange | None:
    if response.status_code == 200:
        response_200 = GitHubAppChange.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())



        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())



        return response_429

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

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
    body: GitHubAppInput,

) -> Response[Error | GitHubAppChange]:
    """ Save a GitHub App entered by hand

     Saves an app the owner already has on GitHub and makes it the app in
    effect with no restart. `clientId` and `privateKey` are enough;
    `appId` and `clientSecret` are optional. The secrets are stored
    encrypted with `ENCRYPTION_KEY` and are write-only: no answer, log
    line or error returns them.

    Nothing changes unless the app checks out. The server asks GitHub for
    the app the key signs for (`GET /app`) and takes the slug, name and
    owner from the answer. It signs that request as `appId` when one is
    sent. Without it, it signs as the client ID ([GitHub accepts either as
    the token's issuer](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-
    github-app/generating-a-json-web-token-jwt-for-a-github-app))
    and takes the App ID from the answer. A key GitHub does not accept, or a
    `clientId` that is not the app's, is a 400 naming the field, and so is
    a missing or malformed field. GitHub can't check the client secret
    from here: a wrong one shows up at sign-in.

    Without `clientSecret`, the secret already saved for the same app is
    kept. For another app, or a first save, none is stored and signing in
    with GitHub is not available until a save sends one.

    With `webhook: true` (the default when `appId` is left out) and a public board address, the server
    then
    sends the webhook URL, its secret and `content_type: json` to
    `PATCH /app/hook/config`. If that fails the app stays saved and in
    effect, and the answer reports `webhook: not_set` until a repeat
    request succeeds.

    The answer is `GitHubAppChange`, as for `DELETE`. When the App ID differs
    from the app in use, the linked GitHub sign-in and the installations
    belonged to the old app and are removed with it, after GitHub is asked
    to revoke the sign-in's grant with the old app's secret. A refused
    revocation still makes the change (`revoked: false`). Saving the same
    `appId` again, with a new secret or key, keeps the sign-in and the
    installations. The webhook secret already saved for the same app is
    kept. Another app is refused with 409 while the GitHub sign-in is
    the only way in.

    A 500 means the change may already be applied: the app can be saved
    and in effect while a later step failed. Read `GET` to see, and send
    the same request again; a repeat is safe, but it reports
    `signInRemoved: false` and `revoked: null` when the first attempt
    already removed the sign-in.

    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. It can enter an app only while the board has
    none it can use, saved or entered in this hold, else 409. A saved app
    that can't be read does not count. The app is checked the same way,
    then kept aside until the sign-in makes its account the owner, or the
    hold ends. Here `clientSecret` is required, since the sign-in needs it. A webhook asked for is set
    once the board is claimed.

    Args:
        body (GitHubAppInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppChange]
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
    body: GitHubAppInput,

) -> Error | GitHubAppChange | None:
    """ Save a GitHub App entered by hand

     Saves an app the owner already has on GitHub and makes it the app in
    effect with no restart. `clientId` and `privateKey` are enough;
    `appId` and `clientSecret` are optional. The secrets are stored
    encrypted with `ENCRYPTION_KEY` and are write-only: no answer, log
    line or error returns them.

    Nothing changes unless the app checks out. The server asks GitHub for
    the app the key signs for (`GET /app`) and takes the slug, name and
    owner from the answer. It signs that request as `appId` when one is
    sent. Without it, it signs as the client ID ([GitHub accepts either as
    the token's issuer](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-
    github-app/generating-a-json-web-token-jwt-for-a-github-app))
    and takes the App ID from the answer. A key GitHub does not accept, or a
    `clientId` that is not the app's, is a 400 naming the field, and so is
    a missing or malformed field. GitHub can't check the client secret
    from here: a wrong one shows up at sign-in.

    Without `clientSecret`, the secret already saved for the same app is
    kept. For another app, or a first save, none is stored and signing in
    with GitHub is not available until a save sends one.

    With `webhook: true` (the default when `appId` is left out) and a public board address, the server
    then
    sends the webhook URL, its secret and `content_type: json` to
    `PATCH /app/hook/config`. If that fails the app stays saved and in
    effect, and the answer reports `webhook: not_set` until a repeat
    request succeeds.

    The answer is `GitHubAppChange`, as for `DELETE`. When the App ID differs
    from the app in use, the linked GitHub sign-in and the installations
    belonged to the old app and are removed with it, after GitHub is asked
    to revoke the sign-in's grant with the old app's secret. A refused
    revocation still makes the change (`revoked: false`). Saving the same
    `appId` again, with a new secret or key, keeps the sign-in and the
    installations. The webhook secret already saved for the same app is
    kept. Another app is refused with 409 while the GitHub sign-in is
    the only way in.

    A 500 means the change may already be applied: the app can be saved
    and in effect while a later step failed. Read `GET` to see, and send
    the same request again; a repeat is safe, but it reports
    `signInRemoved: false` and `revoked: null` when the first attempt
    already removed the sign-in.

    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. It can enter an app only while the board has
    none it can use, saved or entered in this hold, else 409. A saved app
    that can't be read does not count. The app is checked the same way,
    then kept aside until the sign-in makes its account the owner, or the
    hold ends. Here `clientSecret` is required, since the sign-in needs it. A webhook asked for is set
    once the board is claimed.

    Args:
        body (GitHubAppInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppChange
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: GitHubAppInput,

) -> Response[Error | GitHubAppChange]:
    """ Save a GitHub App entered by hand

     Saves an app the owner already has on GitHub and makes it the app in
    effect with no restart. `clientId` and `privateKey` are enough;
    `appId` and `clientSecret` are optional. The secrets are stored
    encrypted with `ENCRYPTION_KEY` and are write-only: no answer, log
    line or error returns them.

    Nothing changes unless the app checks out. The server asks GitHub for
    the app the key signs for (`GET /app`) and takes the slug, name and
    owner from the answer. It signs that request as `appId` when one is
    sent. Without it, it signs as the client ID ([GitHub accepts either as
    the token's issuer](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-
    github-app/generating-a-json-web-token-jwt-for-a-github-app))
    and takes the App ID from the answer. A key GitHub does not accept, or a
    `clientId` that is not the app's, is a 400 naming the field, and so is
    a missing or malformed field. GitHub can't check the client secret
    from here: a wrong one shows up at sign-in.

    Without `clientSecret`, the secret already saved for the same app is
    kept. For another app, or a first save, none is stored and signing in
    with GitHub is not available until a save sends one.

    With `webhook: true` (the default when `appId` is left out) and a public board address, the server
    then
    sends the webhook URL, its secret and `content_type: json` to
    `PATCH /app/hook/config`. If that fails the app stays saved and in
    effect, and the answer reports `webhook: not_set` until a repeat
    request succeeds.

    The answer is `GitHubAppChange`, as for `DELETE`. When the App ID differs
    from the app in use, the linked GitHub sign-in and the installations
    belonged to the old app and are removed with it, after GitHub is asked
    to revoke the sign-in's grant with the old app's secret. A refused
    revocation still makes the change (`revoked: false`). Saving the same
    `appId` again, with a new secret or key, keeps the sign-in and the
    installations. The webhook secret already saved for the same app is
    kept. Another app is refused with 409 while the GitHub sign-in is
    the only way in.

    A 500 means the change may already be applied: the app can be saved
    and in effect while a later step failed. Read `GET` to see, and send
    the same request again; a repeat is safe, but it reports
    `signInRemoved: false` and `revoked: null` when the first attempt
    already removed the sign-in.

    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. It can enter an app only while the board has
    none it can use, saved or entered in this hold, else 409. A saved app
    that can't be read does not count. The app is checked the same way,
    then kept aside until the sign-in makes its account the owner, or the
    hold ends. Here `clientSecret` is required, since the sign-in needs it. A webhook asked for is set
    once the board is claimed.

    Args:
        body (GitHubAppInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppChange]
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
    body: GitHubAppInput,

) -> Error | GitHubAppChange | None:
    """ Save a GitHub App entered by hand

     Saves an app the owner already has on GitHub and makes it the app in
    effect with no restart. `clientId` and `privateKey` are enough;
    `appId` and `clientSecret` are optional. The secrets are stored
    encrypted with `ENCRYPTION_KEY` and are write-only: no answer, log
    line or error returns them.

    Nothing changes unless the app checks out. The server asks GitHub for
    the app the key signs for (`GET /app`) and takes the slug, name and
    owner from the answer. It signs that request as `appId` when one is
    sent. Without it, it signs as the client ID ([GitHub accepts either as
    the token's issuer](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-
    github-app/generating-a-json-web-token-jwt-for-a-github-app))
    and takes the App ID from the answer. A key GitHub does not accept, or a
    `clientId` that is not the app's, is a 400 naming the field, and so is
    a missing or malformed field. GitHub can't check the client secret
    from here: a wrong one shows up at sign-in.

    Without `clientSecret`, the secret already saved for the same app is
    kept. For another app, or a first save, none is stored and signing in
    with GitHub is not available until a save sends one.

    With `webhook: true` (the default when `appId` is left out) and a public board address, the server
    then
    sends the webhook URL, its secret and `content_type: json` to
    `PATCH /app/hook/config`. If that fails the app stays saved and in
    effect, and the answer reports `webhook: not_set` until a repeat
    request succeeds.

    The answer is `GitHubAppChange`, as for `DELETE`. When the App ID differs
    from the app in use, the linked GitHub sign-in and the installations
    belonged to the old app and are removed with it, after GitHub is asked
    to revoke the sign-in's grant with the old app's secret. A refused
    revocation still makes the change (`revoked: false`). Saving the same
    `appId` again, with a new secret or key, keeps the sign-in and the
    installations. The webhook secret already saved for the same app is
    kept. Another app is refused with 409 while the GitHub sign-in is
    the only way in.

    A 500 means the change may already be applied: the app can be saved
    and in effect while a later step failed. Read `GET` to see, and send
    the same request again; a repeat is safe, but it reports
    `signInRemoved: false` and `revoked: null` when the first attempt
    already removed the sign-in.

    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. It can enter an app only while the board has
    none it can use, saved or entered in this hold, else 409. A saved app
    that can't be read does not count. The app is checked the same way,
    then kept aside until the sign-in makes its account the owner, or the
    hold ends. Here `clientSecret` is required, since the sign-in needs it. A webhook asked for is set
    once the board is claimed.

    Args:
        body (GitHubAppInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppChange
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
