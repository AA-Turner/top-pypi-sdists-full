from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_site_connect_input import PluginSiteConnectInput
from ...models.plugin_site_connected import PluginSiteConnected
from ...models.plugin_support_discarded import PluginSupportDiscarded
from ...types import Response


def _get_kwargs(
    *,
    body: PluginSiteConnectInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/plugin-support/connections",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSiteConnected | PluginSupportDiscarded | None:
    if response.status_code == 201:
        response_201 = PluginSiteConnected.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = PluginSupportDiscarded.from_dict(response.json())

        return response_202

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PluginSiteConnected | PluginSupportDiscarded]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginSiteConnectInput,
) -> Response[Error | PluginSiteConnected | PluginSupportDiscarded]:
    """Connect a WordPress site to Zinn® plugin support.

     Called server-side by a Zinn® WordPress plugin (Tranzly, Page Builder Sandwich) after the site owner
    agreed on the plugin's consent screen (WordPress.org Guideline 7). Creates — or reuses — a **support
    contact** for the e-mail address and returns a scoped, revocable connection token **once**. ADR
    0035; contract `docs/plugins-overhaul/x1-x7-contract.md` §2.1.

    ⛔ **A contact is never an organization.** Nothing here creates an org, a user or a membership; a
    contact whose address matches a platform user is linked for staff to see and nothing more (owner,
    D33).

    ⛔ The engine stores only `sha256(token)`. The token's scopes are `support.tickets` and
    `support.diagnostics` and nothing else — no scope administers or logs into the site.

    **Anonymous**: no session, CSRF-exempt. Budgets: 10/hour per IP (charged before the body is parsed)
    and 5/hour per e-mail, `429` with `Retry-After`. A filled `website` honeypot answers `202` and
    stores nothing.

    Args:
        body (PluginSiteConnectInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSiteConnected | PluginSupportDiscarded]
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
    client: AuthenticatedClient | Client,
    body: PluginSiteConnectInput,
) -> Error | PluginSiteConnected | PluginSupportDiscarded | None:
    """Connect a WordPress site to Zinn® plugin support.

     Called server-side by a Zinn® WordPress plugin (Tranzly, Page Builder Sandwich) after the site owner
    agreed on the plugin's consent screen (WordPress.org Guideline 7). Creates — or reuses — a **support
    contact** for the e-mail address and returns a scoped, revocable connection token **once**. ADR
    0035; contract `docs/plugins-overhaul/x1-x7-contract.md` §2.1.

    ⛔ **A contact is never an organization.** Nothing here creates an org, a user or a membership; a
    contact whose address matches a platform user is linked for staff to see and nothing more (owner,
    D33).

    ⛔ The engine stores only `sha256(token)`. The token's scopes are `support.tickets` and
    `support.diagnostics` and nothing else — no scope administers or logs into the site.

    **Anonymous**: no session, CSRF-exempt. Budgets: 10/hour per IP (charged before the body is parsed)
    and 5/hour per e-mail, `429` with `Retry-After`. A filled `website` honeypot answers `202` and
    stores nothing.

    Args:
        body (PluginSiteConnectInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSiteConnected | PluginSupportDiscarded
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginSiteConnectInput,
) -> Response[Error | PluginSiteConnected | PluginSupportDiscarded]:
    """Connect a WordPress site to Zinn® plugin support.

     Called server-side by a Zinn® WordPress plugin (Tranzly, Page Builder Sandwich) after the site owner
    agreed on the plugin's consent screen (WordPress.org Guideline 7). Creates — or reuses — a **support
    contact** for the e-mail address and returns a scoped, revocable connection token **once**. ADR
    0035; contract `docs/plugins-overhaul/x1-x7-contract.md` §2.1.

    ⛔ **A contact is never an organization.** Nothing here creates an org, a user or a membership; a
    contact whose address matches a platform user is linked for staff to see and nothing more (owner,
    D33).

    ⛔ The engine stores only `sha256(token)`. The token's scopes are `support.tickets` and
    `support.diagnostics` and nothing else — no scope administers or logs into the site.

    **Anonymous**: no session, CSRF-exempt. Budgets: 10/hour per IP (charged before the body is parsed)
    and 5/hour per e-mail, `429` with `Retry-After`. A filled `website` honeypot answers `202` and
    stores nothing.

    Args:
        body (PluginSiteConnectInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSiteConnected | PluginSupportDiscarded]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PluginSiteConnectInput,
) -> Error | PluginSiteConnected | PluginSupportDiscarded | None:
    """Connect a WordPress site to Zinn® plugin support.

     Called server-side by a Zinn® WordPress plugin (Tranzly, Page Builder Sandwich) after the site owner
    agreed on the plugin's consent screen (WordPress.org Guideline 7). Creates — or reuses — a **support
    contact** for the e-mail address and returns a scoped, revocable connection token **once**. ADR
    0035; contract `docs/plugins-overhaul/x1-x7-contract.md` §2.1.

    ⛔ **A contact is never an organization.** Nothing here creates an org, a user or a membership; a
    contact whose address matches a platform user is linked for staff to see and nothing more (owner,
    D33).

    ⛔ The engine stores only `sha256(token)`. The token's scopes are `support.tickets` and
    `support.diagnostics` and nothing else — no scope administers or logs into the site.

    **Anonymous**: no session, CSRF-exempt. Budgets: 10/hour per IP (charged before the body is parsed)
    and 5/hour per e-mail, `429` with `Retry-After`. A filled `website` honeypot answers `202` and
    stores nothing.

    Args:
        body (PluginSiteConnectInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSiteConnected | PluginSupportDiscarded
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
