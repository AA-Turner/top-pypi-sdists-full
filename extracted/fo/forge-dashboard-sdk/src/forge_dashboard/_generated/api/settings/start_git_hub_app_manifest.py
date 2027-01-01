from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.git_hub_app_manifest_request import GitHubAppManifestRequest
from ...models.git_hub_app_manifest_start import GitHubAppManifestStart
from typing import cast



def _get_kwargs(
    *,
    body: GitHubAppManifestRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/connections/github/app/manifest",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | GitHubAppManifestStart | None:
    if response.status_code == 200:
        response_200 = GitHubAppManifestStart.from_dict(response.json())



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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | GitHubAppManifestStart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: GitHubAppManifestRequest,

) -> Response[Error | GitHubAppManifestStart]:
    """ Start creating the GitHub App with GitHub's manifest flow

     Builds the app's manifest and a `state`, for the browser to post to
    GitHub ([registering a GitHub App from a
    manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-
    manifest)).
    The client makes a form that posts `manifest` (the object below as a
    JSON string, in a field called `manifest`) to `postUrl`, which already
    carries the `state`. GitHub then asks the person to confirm the name
    and creates the app.

    `state` is random, used once, tied to the browser session that asked
    and valid for one hour (GitHub's own limit for the conversion code).
    The server holds it in memory with where to send the browser back to,
    so a restart drops pending attempts, which only costs a second click.
    It is not returned apart from inside `postUrl`.

    Every address in the manifest comes from the board's configured
    origin (`RP_ORIGIN`), never from the request's `Host` header:
    `url` is the origin, `redirect_url` is
    `GET /api/v1/connections/github/app/created`, `callback_urls` is
    `GET /api/v1/connections/github/callback` and `setup_url` is
    `GET /api/v1/connections/github/installed` with `setup_on_update`.
    The app is private (`public: false`),
    subscribes to no events and does not request OAuth on install. Repository permissions: read and
    write for
    `contents`, `issues`, `pull_requests`, `repository_hooks`, `actions`,
    `workflows` and `deployments` (write lets the board approve a waiting
    deployment); read for `checks`, `statuses`, `administration`,
    `vulnerability_alerts`, `secret_scanning_alerts`,
    `repository_advisories`, `security_events` and `metadata`. Its organization permissions are
    `organization_self_hosted_runners`, `members`,
    `organization_administration`, `organization_plan` and
    `organization_personal_access_tokens`, all read. Its one account
    permission is `plan`, read. The
    suggested `name` is
    unique and at most 34 characters; the person can change it on GitHub.

    `hook_attributes.url` is the board's GitHub webhook address.
    `hook_attributes.active` is `true` only when `webhook` is `true` and
    the board's address is one GitHub can reach (`publicAddress` of
    `GET /api/v1/connections/github/app`); otherwise the webhook is
    inactive and nothing else changes.

    Refused while an app is in effect and its GitHub sign-in is the only
    way in, since the new app would end it: better here than after the app
    exists on GitHub.

    Needs `ENCRYPTION_KEY`, since the app's secrets are stored encrypted.
    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. Its `state` belongs to the hold instead, its
    attempt goes back to `setup`, and it is refused with 409 while the
    board has an app it can use, saved or created in this hold. The
    manifest's webhook address is a placeholder until the board is claimed.

    Args:
        body (GitHubAppManifestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppManifestStart]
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
    body: GitHubAppManifestRequest,

) -> Error | GitHubAppManifestStart | None:
    """ Start creating the GitHub App with GitHub's manifest flow

     Builds the app's manifest and a `state`, for the browser to post to
    GitHub ([registering a GitHub App from a
    manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-
    manifest)).
    The client makes a form that posts `manifest` (the object below as a
    JSON string, in a field called `manifest`) to `postUrl`, which already
    carries the `state`. GitHub then asks the person to confirm the name
    and creates the app.

    `state` is random, used once, tied to the browser session that asked
    and valid for one hour (GitHub's own limit for the conversion code).
    The server holds it in memory with where to send the browser back to,
    so a restart drops pending attempts, which only costs a second click.
    It is not returned apart from inside `postUrl`.

    Every address in the manifest comes from the board's configured
    origin (`RP_ORIGIN`), never from the request's `Host` header:
    `url` is the origin, `redirect_url` is
    `GET /api/v1/connections/github/app/created`, `callback_urls` is
    `GET /api/v1/connections/github/callback` and `setup_url` is
    `GET /api/v1/connections/github/installed` with `setup_on_update`.
    The app is private (`public: false`),
    subscribes to no events and does not request OAuth on install. Repository permissions: read and
    write for
    `contents`, `issues`, `pull_requests`, `repository_hooks`, `actions`,
    `workflows` and `deployments` (write lets the board approve a waiting
    deployment); read for `checks`, `statuses`, `administration`,
    `vulnerability_alerts`, `secret_scanning_alerts`,
    `repository_advisories`, `security_events` and `metadata`. Its organization permissions are
    `organization_self_hosted_runners`, `members`,
    `organization_administration`, `organization_plan` and
    `organization_personal_access_tokens`, all read. Its one account
    permission is `plan`, read. The
    suggested `name` is
    unique and at most 34 characters; the person can change it on GitHub.

    `hook_attributes.url` is the board's GitHub webhook address.
    `hook_attributes.active` is `true` only when `webhook` is `true` and
    the board's address is one GitHub can reach (`publicAddress` of
    `GET /api/v1/connections/github/app`); otherwise the webhook is
    inactive and nothing else changes.

    Refused while an app is in effect and its GitHub sign-in is the only
    way in, since the new app would end it: better here than after the app
    exists on GitHub.

    Needs `ENCRYPTION_KEY`, since the app's secrets are stored encrypted.
    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. Its `state` belongs to the hold instead, its
    attempt goes back to `setup`, and it is refused with 409 while the
    board has an app it can use, saved or created in this hold. The
    manifest's webhook address is a placeholder until the board is claimed.

    Args:
        body (GitHubAppManifestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppManifestStart
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: GitHubAppManifestRequest,

) -> Response[Error | GitHubAppManifestStart]:
    """ Start creating the GitHub App with GitHub's manifest flow

     Builds the app's manifest and a `state`, for the browser to post to
    GitHub ([registering a GitHub App from a
    manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-
    manifest)).
    The client makes a form that posts `manifest` (the object below as a
    JSON string, in a field called `manifest`) to `postUrl`, which already
    carries the `state`. GitHub then asks the person to confirm the name
    and creates the app.

    `state` is random, used once, tied to the browser session that asked
    and valid for one hour (GitHub's own limit for the conversion code).
    The server holds it in memory with where to send the browser back to,
    so a restart drops pending attempts, which only costs a second click.
    It is not returned apart from inside `postUrl`.

    Every address in the manifest comes from the board's configured
    origin (`RP_ORIGIN`), never from the request's `Host` header:
    `url` is the origin, `redirect_url` is
    `GET /api/v1/connections/github/app/created`, `callback_urls` is
    `GET /api/v1/connections/github/callback` and `setup_url` is
    `GET /api/v1/connections/github/installed` with `setup_on_update`.
    The app is private (`public: false`),
    subscribes to no events and does not request OAuth on install. Repository permissions: read and
    write for
    `contents`, `issues`, `pull_requests`, `repository_hooks`, `actions`,
    `workflows` and `deployments` (write lets the board approve a waiting
    deployment); read for `checks`, `statuses`, `administration`,
    `vulnerability_alerts`, `secret_scanning_alerts`,
    `repository_advisories`, `security_events` and `metadata`. Its organization permissions are
    `organization_self_hosted_runners`, `members`,
    `organization_administration`, `organization_plan` and
    `organization_personal_access_tokens`, all read. Its one account
    permission is `plan`, read. The
    suggested `name` is
    unique and at most 34 characters; the person can change it on GitHub.

    `hook_attributes.url` is the board's GitHub webhook address.
    `hook_attributes.active` is `true` only when `webhook` is `true` and
    the board's address is one GitHub can reach (`publicAddress` of
    `GET /api/v1/connections/github/app`); otherwise the webhook is
    inactive and nothing else changes.

    Refused while an app is in effect and its GitHub sign-in is the only
    way in, since the new app would end it: better here than after the app
    exists on GitHub.

    Needs `ENCRYPTION_KEY`, since the app's secrets are stored encrypted.
    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. Its `state` belongs to the hold instead, its
    attempt goes back to `setup`, and it is refused with 409 while the
    board has an app it can use, saved or created in this hold. The
    manifest's webhook address is a placeholder until the board is claimed.

    Args:
        body (GitHubAppManifestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubAppManifestStart]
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
    body: GitHubAppManifestRequest,

) -> Error | GitHubAppManifestStart | None:
    """ Start creating the GitHub App with GitHub's manifest flow

     Builds the app's manifest and a `state`, for the browser to post to
    GitHub ([registering a GitHub App from a
    manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-
    manifest)).
    The client makes a form that posts `manifest` (the object below as a
    JSON string, in a field called `manifest`) to `postUrl`, which already
    carries the `state`. GitHub then asks the person to confirm the name
    and creates the app.

    `state` is random, used once, tied to the browser session that asked
    and valid for one hour (GitHub's own limit for the conversion code).
    The server holds it in memory with where to send the browser back to,
    so a restart drops pending attempts, which only costs a second click.
    It is not returned apart from inside `postUrl`.

    Every address in the manifest comes from the board's configured
    origin (`RP_ORIGIN`), never from the request's `Host` header:
    `url` is the origin, `redirect_url` is
    `GET /api/v1/connections/github/app/created`, `callback_urls` is
    `GET /api/v1/connections/github/callback` and `setup_url` is
    `GET /api/v1/connections/github/installed` with `setup_on_update`.
    The app is private (`public: false`),
    subscribes to no events and does not request OAuth on install. Repository permissions: read and
    write for
    `contents`, `issues`, `pull_requests`, `repository_hooks`, `actions`,
    `workflows` and `deployments` (write lets the board approve a waiting
    deployment); read for `checks`, `statuses`, `administration`,
    `vulnerability_alerts`, `secret_scanning_alerts`,
    `repository_advisories`, `security_events` and `metadata`. Its organization permissions are
    `organization_self_hosted_runners`, `members`,
    `organization_administration`, `organization_plan` and
    `organization_personal_access_tokens`, all read. Its one account
    permission is `plan`, read. The
    suggested `name` is
    unique and at most 34 characters; the person can change it on GitHub.

    `hook_attributes.url` is the board's GitHub webhook address.
    `hook_attributes.active` is `true` only when `webhook` is `true` and
    the board's address is one GitHub can reach (`publicAddress` of
    `GET /api/v1/connections/github/app`); otherwise the webhook is
    inactive and nothing else changes.

    Refused while an app is in effect and its GitHub sign-in is the only
    way in, since the new app would end it: better here than after the app
    exists on GitHub.

    Needs `ENCRYPTION_KEY`, since the app's secrets are stored encrypted.
    A signed-in browser session only: a personal API token is refused
    with 403. The exception is the browser holding setup for `github`,
    which needs no session. Its `state` belongs to the hold instead, its
    attempt goes back to `setup`, and it is refused with 409 while the
    board has an app it can use, saved or created in this hold. The
    manifest's webhook address is a placeholder until the board is claimed.

    Args:
        body (GitHubAppManifestRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubAppManifestStart
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
