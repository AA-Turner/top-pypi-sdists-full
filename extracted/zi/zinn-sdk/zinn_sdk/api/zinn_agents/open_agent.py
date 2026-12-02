from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_open_link import AgentOpenLink
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    agent_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agents/{agent_id}/open".format(
            agent_id=quote(str(agent_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentOpenLink | Error | None:
    if response.status_code == 200:
        response_200 = AgentOpenLink.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentOpenLink | Error]:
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
) -> Response[AgentOpenLink | Error]:
    """A one-click, single-use link that opens the agent app signed in.

     Every `*.zinnagents.com` request passes our sign-in check before it can reach the agent's pod
    (docs/1047 §12): only the OWNER of the agent's organisation gets through (`agents.login.reveal`; not
    `dev`, not any read role, not an owner of another organisation), and everyone else gets 401/403 from
    the check. This call returns `url` — `https://<agent>/_zinn/open?t=<ticket>` — where the ticket is
    signed, bound to this agent, its organisation, the caller and the agent's host, valid for
    `expires_in` seconds and redeemable ONCE. Redeeming it audit-logs `agent.edge_login`, sets a host-
    only session cookie on the agent's host and redirects to the app, already signed in: OpenClaw runs
    in trusted-proxy mode with device auto-approval (no token, no pairing step) and Hermes receives its
    basic-auth credentials from the check. The session is re-checked on every request, so a removed
    owner or a paused agent loses access within seconds. Session users only (an API key gets 404).
    Refused with `409 LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is
    not in good standing. A POST, `no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentOpenLink | Error]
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
) -> AgentOpenLink | Error | None:
    """A one-click, single-use link that opens the agent app signed in.

     Every `*.zinnagents.com` request passes our sign-in check before it can reach the agent's pod
    (docs/1047 §12): only the OWNER of the agent's organisation gets through (`agents.login.reveal`; not
    `dev`, not any read role, not an owner of another organisation), and everyone else gets 401/403 from
    the check. This call returns `url` — `https://<agent>/_zinn/open?t=<ticket>` — where the ticket is
    signed, bound to this agent, its organisation, the caller and the agent's host, valid for
    `expires_in` seconds and redeemable ONCE. Redeeming it audit-logs `agent.edge_login`, sets a host-
    only session cookie on the agent's host and redirects to the app, already signed in: OpenClaw runs
    in trusted-proxy mode with device auto-approval (no token, no pairing step) and Hermes receives its
    basic-auth credentials from the check. The session is re-checked on every request, so a removed
    owner or a paused agent loses access within seconds. Session users only (an API key gets 404).
    Refused with `409 LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is
    not in good standing. A POST, `no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentOpenLink | Error
    """

    return sync_detailed(
        agent_id=agent_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentOpenLink | Error]:
    """A one-click, single-use link that opens the agent app signed in.

     Every `*.zinnagents.com` request passes our sign-in check before it can reach the agent's pod
    (docs/1047 §12): only the OWNER of the agent's organisation gets through (`agents.login.reveal`; not
    `dev`, not any read role, not an owner of another organisation), and everyone else gets 401/403 from
    the check. This call returns `url` — `https://<agent>/_zinn/open?t=<ticket>` — where the ticket is
    signed, bound to this agent, its organisation, the caller and the agent's host, valid for
    `expires_in` seconds and redeemable ONCE. Redeeming it audit-logs `agent.edge_login`, sets a host-
    only session cookie on the agent's host and redirects to the app, already signed in: OpenClaw runs
    in trusted-proxy mode with device auto-approval (no token, no pairing step) and Hermes receives its
    basic-auth credentials from the check. The session is re-checked on every request, so a removed
    owner or a paused agent loses access within seconds. Session users only (an API key gets 404).
    Refused with `409 LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is
    not in good standing. A POST, `no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentOpenLink | Error]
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
) -> AgentOpenLink | Error | None:
    """A one-click, single-use link that opens the agent app signed in.

     Every `*.zinnagents.com` request passes our sign-in check before it can reach the agent's pod
    (docs/1047 §12): only the OWNER of the agent's organisation gets through (`agents.login.reveal`; not
    `dev`, not any read role, not an owner of another organisation), and everyone else gets 401/403 from
    the check. This call returns `url` — `https://<agent>/_zinn/open?t=<ticket>` — where the ticket is
    signed, bound to this agent, its organisation, the caller and the agent's host, valid for
    `expires_in` seconds and redeemable ONCE. Redeeming it audit-logs `agent.edge_login`, sets a host-
    only session cookie on the agent's host and redirects to the app, already signed in: OpenClaw runs
    in trusted-proxy mode with device auto-approval (no token, no pairing step) and Hermes receives its
    basic-auth credentials from the check. The session is re-checked on every request, so a removed
    owner or a paused agent loses access within seconds. Session users only (an API key gets 404).
    Refused with `409 LOGIN_PAUSED` while the agent is paused and `402 LOGIN_UNPAID` while its plan is
    not in good standing. A POST, `no-store`.

    Args:
        agent_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentOpenLink | Error
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            client=client,
        )
    ).parsed
