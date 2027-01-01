from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.pull_request_bot_rebase_request import PullRequestBotRebaseRequest
from typing import cast



def _get_kwargs(
    *,
    body: PullRequestBotRebaseRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/pull-requests/bot-rebase",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ActionError | Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = ActionError.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = ActionError.from_dict(response.json())



        return response_404

    if response.status_code == 409:
        response_409 = ActionError.from_dict(response.json())



        return response_409

    if response.status_code == 429:
        response_429 = ActionError.from_dict(response.json())



        return response_429

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 502:
        response_502 = ActionError.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ActionError | Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PullRequestBotRebaseRequest,

) -> Response[ActionError | Any | Error]:
    """ Ask the dependency bot that opened a pull request to rebase it or recreate it, on the signed-in
    user's behalf

     One action for every dependency bot. The server reads the pull
    request's author and picks the bot's own mechanism, so a caller
    never names the bot: `@dependabot rebase` or `@dependabot recreate`
    as a comment for a Dependabot pull request on GitHub, and for a
    Renovate pull request the `rebase-check` checkbox in the body (or
    the signed-in user's own rebase label when the body has none).
    `action` is validated server-side and nothing else is ever sent.

    `rebase` works for both bots. `recreate` is Dependabot's own
    command and Renovate has no equivalent, so it is refused with
    `unsupported`. Dependabot doesn't run on Forgejo, so every action
    on a Forgejo Dependabot pull request is `unsupported` too. A
    refusal made for `unsupported` never reaches the forge.

    When the forge refuses, the server re-reads the pull request and
    answers an `ActionError` (see Merge): `already_merged` or
    `already_closed` when the row was stale, otherwise a `code` and a
    plain-words `message` safe to show a person.

    Args:
        body (PullRequestBotRebaseRequest): Which pull request to act on, and what to ask its
            dependency bot. The server picks the bot from the pull request's author.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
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
    body: PullRequestBotRebaseRequest,

) -> ActionError | Any | Error | None:
    """ Ask the dependency bot that opened a pull request to rebase it or recreate it, on the signed-in
    user's behalf

     One action for every dependency bot. The server reads the pull
    request's author and picks the bot's own mechanism, so a caller
    never names the bot: `@dependabot rebase` or `@dependabot recreate`
    as a comment for a Dependabot pull request on GitHub, and for a
    Renovate pull request the `rebase-check` checkbox in the body (or
    the signed-in user's own rebase label when the body has none).
    `action` is validated server-side and nothing else is ever sent.

    `rebase` works for both bots. `recreate` is Dependabot's own
    command and Renovate has no equivalent, so it is refused with
    `unsupported`. Dependabot doesn't run on Forgejo, so every action
    on a Forgejo Dependabot pull request is `unsupported` too. A
    refusal made for `unsupported` never reaches the forge.

    When the forge refuses, the server re-reads the pull request and
    answers an `ActionError` (see Merge): `already_merged` or
    `already_closed` when the row was stale, otherwise a `code` and a
    plain-words `message` safe to show a person.

    Args:
        body (PullRequestBotRebaseRequest): Which pull request to act on, and what to ask its
            dependency bot. The server picks the bot from the pull request's author.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PullRequestBotRebaseRequest,

) -> Response[ActionError | Any | Error]:
    """ Ask the dependency bot that opened a pull request to rebase it or recreate it, on the signed-in
    user's behalf

     One action for every dependency bot. The server reads the pull
    request's author and picks the bot's own mechanism, so a caller
    never names the bot: `@dependabot rebase` or `@dependabot recreate`
    as a comment for a Dependabot pull request on GitHub, and for a
    Renovate pull request the `rebase-check` checkbox in the body (or
    the signed-in user's own rebase label when the body has none).
    `action` is validated server-side and nothing else is ever sent.

    `rebase` works for both bots. `recreate` is Dependabot's own
    command and Renovate has no equivalent, so it is refused with
    `unsupported`. Dependabot doesn't run on Forgejo, so every action
    on a Forgejo Dependabot pull request is `unsupported` too. A
    refusal made for `unsupported` never reaches the forge.

    When the forge refuses, the server re-reads the pull request and
    answers an `ActionError` (see Merge): `already_merged` or
    `already_closed` when the row was stale, otherwise a `code` and a
    plain-words `message` safe to show a person.

    Args:
        body (PullRequestBotRebaseRequest): Which pull request to act on, and what to ask its
            dependency bot. The server picks the bot from the pull request's author.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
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
    body: PullRequestBotRebaseRequest,

) -> ActionError | Any | Error | None:
    """ Ask the dependency bot that opened a pull request to rebase it or recreate it, on the signed-in
    user's behalf

     One action for every dependency bot. The server reads the pull
    request's author and picks the bot's own mechanism, so a caller
    never names the bot: `@dependabot rebase` or `@dependabot recreate`
    as a comment for a Dependabot pull request on GitHub, and for a
    Renovate pull request the `rebase-check` checkbox in the body (or
    the signed-in user's own rebase label when the body has none).
    `action` is validated server-side and nothing else is ever sent.

    `rebase` works for both bots. `recreate` is Dependabot's own
    command and Renovate has no equivalent, so it is refused with
    `unsupported`. Dependabot doesn't run on Forgejo, so every action
    on a Forgejo Dependabot pull request is `unsupported` too. A
    refusal made for `unsupported` never reaches the forge.

    When the forge refuses, the server re-reads the pull request and
    answers an `ActionError` (see Merge): `already_merged` or
    `already_closed` when the row was stale, otherwise a `code` and a
    plain-words `message` safe to show a person.

    Args:
        body (PullRequestBotRebaseRequest): Which pull request to act on, and what to ask its
            dependency bot. The server picks the bot from the pull request's author.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
