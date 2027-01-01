from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    code: str | Unset = UNSET,
    state: str | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    params["code"] = code

    params["state"] = state


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/connections/github/app/created",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | Error | None:
    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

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
    code: str | Unset = UNSET,
    state: str | Unset = UNSET,

) -> Response[Any | Error]:
    """ GitHub's redirect back after the app is created

     The manifest's `redirect_url`. GitHub sends the browser here with a
    temporary `code` and the `state` it was given. The state is checked
    first: it must be one this server issued, to this browser session (or
    to this browser's setup hold, and then the app is kept aside until the
    sign-in instead of being stored), unused and under an hour old. It is used up by the check, so a
    replay
    fails. Then the server exchanges the code
    (`POST /app-manifests/{code}/conversions`,
    [docs](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest)),
    stores the returned app encrypted as `PUT /api/v1/connections/github/app`
    does, and applies it with no restart, with the same effect on a
    sign-in and installations of another app.

    The client secret, private key and webhook secret GitHub returns are
    stored and never logged, returned or put in the redirect; neither is
    the code. When the app was made with the webhook on, the server also
    sets the webhook's address, secret and `content_type: json` on GitHub
    (`PATCH /app/hook/config`). If that fails the app stays saved and
    in effect, and the redirect adds `webhook=not_set`.

    When the new app removed a linked sign-in of another app and GitHub
    didn't confirm revoking its grant, a `settings` attempt's redirect
    adds `revoke=not_confirmed` (GitHub refused or couldn't be reached) or
    `revoke=not_tried` (no app was in use to revoke it as), so the owner
    can revoke it by hand. It comes with `webhook=not_set` or
    `error=apply_failed` when those apply too, and is left out when GitHub
    confirmed or no sign-in was linked.

    Where the browser goes was fixed when the attempt started
    (`returnTo`); nothing in this request can change it. A `setup` attempt
    goes to `/setup`, a `settings` or `account` one to
    `/settings.html#connections`.
    `error=last_way_in` means the new app would end the only way to sign
    in, so it was not stored: it exists on GitHub only.
    A state that is missing, unknown, used, expired or another session's
    goes to `/setup?error=app_invalid_state`, and the app is not touched.
    Any other failure stores nothing and goes to the page the attempt
    started from with `error=app_creation_failed` (GitHub refuses the code
    with 404 or 422, or cannot be reached), or `error=app_save_failed` (the exchange
    worked but the app could not be stored; it exists on GitHub only, so
    delete it there and start again). `error=apply_failed` is different:
    the app is stored and may already be in effect, so check
    `GET /api/v1/connections/github/app` and, if it is not in use, repeat
    `PUT /api/v1/connections/github/app` or restart. Nothing is deleted
    on GitHub in that case. These four codes (`app_invalid_state`,
    `app_creation_failed`, `app_save_failed`, `apply_failed`) belong to
    this flow only; sign-in and install use `invalid_state` and
    `save_failed`. For `settings` every error also carries
    `forge=github`. When the person leaves GitHub without creating the app
    this endpoint is never called, so nothing changes. A session that
    expires mid-flow answers 401 here, and the person starts again.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Args:
        code (str | Unset):
        state (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
     """


    kwargs = _get_kwargs(
        code=code,
state=state,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    code: str | Unset = UNSET,
    state: str | Unset = UNSET,

) -> Any | Error | None:
    """ GitHub's redirect back after the app is created

     The manifest's `redirect_url`. GitHub sends the browser here with a
    temporary `code` and the `state` it was given. The state is checked
    first: it must be one this server issued, to this browser session (or
    to this browser's setup hold, and then the app is kept aside until the
    sign-in instead of being stored), unused and under an hour old. It is used up by the check, so a
    replay
    fails. Then the server exchanges the code
    (`POST /app-manifests/{code}/conversions`,
    [docs](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest)),
    stores the returned app encrypted as `PUT /api/v1/connections/github/app`
    does, and applies it with no restart, with the same effect on a
    sign-in and installations of another app.

    The client secret, private key and webhook secret GitHub returns are
    stored and never logged, returned or put in the redirect; neither is
    the code. When the app was made with the webhook on, the server also
    sets the webhook's address, secret and `content_type: json` on GitHub
    (`PATCH /app/hook/config`). If that fails the app stays saved and
    in effect, and the redirect adds `webhook=not_set`.

    When the new app removed a linked sign-in of another app and GitHub
    didn't confirm revoking its grant, a `settings` attempt's redirect
    adds `revoke=not_confirmed` (GitHub refused or couldn't be reached) or
    `revoke=not_tried` (no app was in use to revoke it as), so the owner
    can revoke it by hand. It comes with `webhook=not_set` or
    `error=apply_failed` when those apply too, and is left out when GitHub
    confirmed or no sign-in was linked.

    Where the browser goes was fixed when the attempt started
    (`returnTo`); nothing in this request can change it. A `setup` attempt
    goes to `/setup`, a `settings` or `account` one to
    `/settings.html#connections`.
    `error=last_way_in` means the new app would end the only way to sign
    in, so it was not stored: it exists on GitHub only.
    A state that is missing, unknown, used, expired or another session's
    goes to `/setup?error=app_invalid_state`, and the app is not touched.
    Any other failure stores nothing and goes to the page the attempt
    started from with `error=app_creation_failed` (GitHub refuses the code
    with 404 or 422, or cannot be reached), or `error=app_save_failed` (the exchange
    worked but the app could not be stored; it exists on GitHub only, so
    delete it there and start again). `error=apply_failed` is different:
    the app is stored and may already be in effect, so check
    `GET /api/v1/connections/github/app` and, if it is not in use, repeat
    `PUT /api/v1/connections/github/app` or restart. Nothing is deleted
    on GitHub in that case. These four codes (`app_invalid_state`,
    `app_creation_failed`, `app_save_failed`, `apply_failed`) belong to
    this flow only; sign-in and install use `invalid_state` and
    `save_failed`. For `settings` every error also carries
    `forge=github`. When the person leaves GitHub without creating the app
    this endpoint is never called, so nothing changes. A session that
    expires mid-flow answers 401 here, and the person starts again.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Args:
        code (str | Unset):
        state (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return sync_detailed(
        client=client,
code=code,
state=state,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    code: str | Unset = UNSET,
    state: str | Unset = UNSET,

) -> Response[Any | Error]:
    """ GitHub's redirect back after the app is created

     The manifest's `redirect_url`. GitHub sends the browser here with a
    temporary `code` and the `state` it was given. The state is checked
    first: it must be one this server issued, to this browser session (or
    to this browser's setup hold, and then the app is kept aside until the
    sign-in instead of being stored), unused and under an hour old. It is used up by the check, so a
    replay
    fails. Then the server exchanges the code
    (`POST /app-manifests/{code}/conversions`,
    [docs](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest)),
    stores the returned app encrypted as `PUT /api/v1/connections/github/app`
    does, and applies it with no restart, with the same effect on a
    sign-in and installations of another app.

    The client secret, private key and webhook secret GitHub returns are
    stored and never logged, returned or put in the redirect; neither is
    the code. When the app was made with the webhook on, the server also
    sets the webhook's address, secret and `content_type: json` on GitHub
    (`PATCH /app/hook/config`). If that fails the app stays saved and
    in effect, and the redirect adds `webhook=not_set`.

    When the new app removed a linked sign-in of another app and GitHub
    didn't confirm revoking its grant, a `settings` attempt's redirect
    adds `revoke=not_confirmed` (GitHub refused or couldn't be reached) or
    `revoke=not_tried` (no app was in use to revoke it as), so the owner
    can revoke it by hand. It comes with `webhook=not_set` or
    `error=apply_failed` when those apply too, and is left out when GitHub
    confirmed or no sign-in was linked.

    Where the browser goes was fixed when the attempt started
    (`returnTo`); nothing in this request can change it. A `setup` attempt
    goes to `/setup`, a `settings` or `account` one to
    `/settings.html#connections`.
    `error=last_way_in` means the new app would end the only way to sign
    in, so it was not stored: it exists on GitHub only.
    A state that is missing, unknown, used, expired or another session's
    goes to `/setup?error=app_invalid_state`, and the app is not touched.
    Any other failure stores nothing and goes to the page the attempt
    started from with `error=app_creation_failed` (GitHub refuses the code
    with 404 or 422, or cannot be reached), or `error=app_save_failed` (the exchange
    worked but the app could not be stored; it exists on GitHub only, so
    delete it there and start again). `error=apply_failed` is different:
    the app is stored and may already be in effect, so check
    `GET /api/v1/connections/github/app` and, if it is not in use, repeat
    `PUT /api/v1/connections/github/app` or restart. Nothing is deleted
    on GitHub in that case. These four codes (`app_invalid_state`,
    `app_creation_failed`, `app_save_failed`, `apply_failed`) belong to
    this flow only; sign-in and install use `invalid_state` and
    `save_failed`. For `settings` every error also carries
    `forge=github`. When the person leaves GitHub without creating the app
    this endpoint is never called, so nothing changes. A session that
    expires mid-flow answers 401 here, and the person starts again.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Args:
        code (str | Unset):
        state (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
     """


    kwargs = _get_kwargs(
        code=code,
state=state,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    code: str | Unset = UNSET,
    state: str | Unset = UNSET,

) -> Any | Error | None:
    """ GitHub's redirect back after the app is created

     The manifest's `redirect_url`. GitHub sends the browser here with a
    temporary `code` and the `state` it was given. The state is checked
    first: it must be one this server issued, to this browser session (or
    to this browser's setup hold, and then the app is kept aside until the
    sign-in instead of being stored), unused and under an hour old. It is used up by the check, so a
    replay
    fails. Then the server exchanges the code
    (`POST /app-manifests/{code}/conversions`,
    [docs](https://docs.github.com/en/rest/apps/apps#create-a-github-app-from-a-manifest)),
    stores the returned app encrypted as `PUT /api/v1/connections/github/app`
    does, and applies it with no restart, with the same effect on a
    sign-in and installations of another app.

    The client secret, private key and webhook secret GitHub returns are
    stored and never logged, returned or put in the redirect; neither is
    the code. When the app was made with the webhook on, the server also
    sets the webhook's address, secret and `content_type: json` on GitHub
    (`PATCH /app/hook/config`). If that fails the app stays saved and
    in effect, and the redirect adds `webhook=not_set`.

    When the new app removed a linked sign-in of another app and GitHub
    didn't confirm revoking its grant, a `settings` attempt's redirect
    adds `revoke=not_confirmed` (GitHub refused or couldn't be reached) or
    `revoke=not_tried` (no app was in use to revoke it as), so the owner
    can revoke it by hand. It comes with `webhook=not_set` or
    `error=apply_failed` when those apply too, and is left out when GitHub
    confirmed or no sign-in was linked.

    Where the browser goes was fixed when the attempt started
    (`returnTo`); nothing in this request can change it. A `setup` attempt
    goes to `/setup`, a `settings` or `account` one to
    `/settings.html#connections`.
    `error=last_way_in` means the new app would end the only way to sign
    in, so it was not stored: it exists on GitHub only.
    A state that is missing, unknown, used, expired or another session's
    goes to `/setup?error=app_invalid_state`, and the app is not touched.
    Any other failure stores nothing and goes to the page the attempt
    started from with `error=app_creation_failed` (GitHub refuses the code
    with 404 or 422, or cannot be reached), or `error=app_save_failed` (the exchange
    worked but the app could not be stored; it exists on GitHub only, so
    delete it there and start again). `error=apply_failed` is different:
    the app is stored and may already be in effect, so check
    `GET /api/v1/connections/github/app` and, if it is not in use, repeat
    `PUT /api/v1/connections/github/app` or restart. Nothing is deleted
    on GitHub in that case. These four codes (`app_invalid_state`,
    `app_creation_failed`, `app_save_failed`, `apply_failed`) belong to
    this flow only; sign-in and install use `invalid_state` and
    `save_failed`. For `settings` every error also carries
    `forge=github`. When the person leaves GitHub without creating the app
    this endpoint is never called, so nothing changes. A session that
    expires mid-flow answers 401 here, and the person starts again.

    A signed-in browser session only: a personal API token is refused
    with 403.

    Args:
        code (str | Unset):
        state (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return (await asyncio_detailed(
        client=client,
code=code,
state=state,

    )).parsed
