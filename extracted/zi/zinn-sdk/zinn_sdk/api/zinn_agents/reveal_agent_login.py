from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_login import AgentLogin
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    agent_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agents/{agent_id}/login".format(
            agent_id=quote(str(agent_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentLogin | Error | None:
    if response.status_code == 200:
        response_200 = AgentLogin.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AgentLogin | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentLogin | Error]:
    """Show how to sign in to the agent app (its token or password).

     Gated on `agents.login.reveal` — its own permission, held by the organisation OWNER only (not `dev`,
    not any read role), because the secret opens the agent and everything it is connected to. Every call
    is audit-logged as `agent.login_revealed`; the audit row and the logs carry no part of the secret.
    The secret is recomputed from the agent id on each call and stored nowhere. `method` is `password`
    (Hermes: `username` + `secret` — a backup; the Open button already signs in), `open` (OpenClaw: no
    secret exists — our sign-in check in front of the agent signs the owner in from `openAgent`),
    `app_account` (Paperclip, Activepieces: the app has its own account sign-up on first visit; no
    secret), or `token` (an app that reads its token from a URL fragment; none today). Refused with `409
    LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is not in good
    standing. ⛔ **A POST rather than a GET on purpose**: a GET would put the credential in browser
    history and proxy logs. The response is `Cache-Control: no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentLogin | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgentLogin | Error | None:
    """Show how to sign in to the agent app (its token or password).

     Gated on `agents.login.reveal` — its own permission, held by the organisation OWNER only (not `dev`,
    not any read role), because the secret opens the agent and everything it is connected to. Every call
    is audit-logged as `agent.login_revealed`; the audit row and the logs carry no part of the secret.
    The secret is recomputed from the agent id on each call and stored nowhere. `method` is `password`
    (Hermes: `username` + `secret` — a backup; the Open button already signs in), `open` (OpenClaw: no
    secret exists — our sign-in check in front of the agent signs the owner in from `openAgent`),
    `app_account` (Paperclip, Activepieces: the app has its own account sign-up on first visit; no
    secret), or `token` (an app that reads its token from a URL fragment; none today). Refused with `409
    LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is not in good
    standing. ⛔ **A POST rather than a GET on purpose**: a GET would put the credential in browser
    history and proxy logs. The response is `Cache-Control: no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentLogin | Error
    """

    return sync_detailed(
        agent_id=agent_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentLogin | Error]:
    """Show how to sign in to the agent app (its token or password).

     Gated on `agents.login.reveal` — its own permission, held by the organisation OWNER only (not `dev`,
    not any read role), because the secret opens the agent and everything it is connected to. Every call
    is audit-logged as `agent.login_revealed`; the audit row and the logs carry no part of the secret.
    The secret is recomputed from the agent id on each call and stored nowhere. `method` is `password`
    (Hermes: `username` + `secret` — a backup; the Open button already signs in), `open` (OpenClaw: no
    secret exists — our sign-in check in front of the agent signs the owner in from `openAgent`),
    `app_account` (Paperclip, Activepieces: the app has its own account sign-up on first visit; no
    secret), or `token` (an app that reads its token from a URL fragment; none today). Refused with `409
    LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is not in good
    standing. ⛔ **A POST rather than a GET on purpose**: a GET would put the credential in browser
    history and proxy logs. The response is `Cache-Control: no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentLogin | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgentLogin | Error | None:
    """Show how to sign in to the agent app (its token or password).

     Gated on `agents.login.reveal` — its own permission, held by the organisation OWNER only (not `dev`,
    not any read role), because the secret opens the agent and everything it is connected to. Every call
    is audit-logged as `agent.login_revealed`; the audit row and the logs carry no part of the secret.
    The secret is recomputed from the agent id on each call and stored nowhere. `method` is `password`
    (Hermes: `username` + `secret` — a backup; the Open button already signs in), `open` (OpenClaw: no
    secret exists — our sign-in check in front of the agent signs the owner in from `openAgent`),
    `app_account` (Paperclip, Activepieces: the app has its own account sign-up on first visit; no
    secret), or `token` (an app that reads its token from a URL fragment; none today). Refused with `409
    LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is not in good
    standing. ⛔ **A POST rather than a GET on purpose**: a GET would put the credential in browser
    history and proxy logs. The response is `Cache-Control: no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentLogin | Error
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            client=client,
        )
    ).parsed
