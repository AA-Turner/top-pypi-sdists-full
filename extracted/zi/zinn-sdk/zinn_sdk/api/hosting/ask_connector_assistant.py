from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ask_connector_assistant_body import AskConnectorAssistantBody
from ...models.ask_connector_assistant_response_200 import AskConnectorAssistantResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AskConnectorAssistantBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connector/assistant/ask",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AskConnectorAssistantResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AskConnectorAssistantResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AskConnectorAssistantResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AskConnectorAssistantBody,
) -> Response[AskConnectorAssistantResponse200 | Error]:
    """Ask Zinn® from the site's wp-admin — called by the Zinn® Connector WordPress plugin.

     **Unauthenticated by session, authorised by the per-site connector token** issued at pairing. The
    answer comes from the same assistant as the dashboard, bound to the ONE site the token names: it
    reads that site (and public DNS, certificates, our knowledge base and catalogue), never the
    account's other sites, orders, invoices or tickets, and it offers no hosting change.

    ⛔ Nothing here changes the site. `proposals` are changes the assistant PREPARED inside WordPress
    (deactivate one active plugin, or re-save permalinks); the plugin shows each as a preview and makes
    it only when the admin presses Apply, with WordPress's own functions under that admin's capability
    (WordPress.org: nothing administers a site from outside it without the user's action). An unknown or
    revoked token is a `404`; an account not in good standing gets the assistant's own refusal (`503`
    with a reason code).

    Args:
        body (AskConnectorAssistantBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AskConnectorAssistantResponse200 | Error]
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
    body: AskConnectorAssistantBody,
) -> AskConnectorAssistantResponse200 | Error | None:
    """Ask Zinn® from the site's wp-admin — called by the Zinn® Connector WordPress plugin.

     **Unauthenticated by session, authorised by the per-site connector token** issued at pairing. The
    answer comes from the same assistant as the dashboard, bound to the ONE site the token names: it
    reads that site (and public DNS, certificates, our knowledge base and catalogue), never the
    account's other sites, orders, invoices or tickets, and it offers no hosting change.

    ⛔ Nothing here changes the site. `proposals` are changes the assistant PREPARED inside WordPress
    (deactivate one active plugin, or re-save permalinks); the plugin shows each as a preview and makes
    it only when the admin presses Apply, with WordPress's own functions under that admin's capability
    (WordPress.org: nothing administers a site from outside it without the user's action). An unknown or
    revoked token is a `404`; an account not in good standing gets the assistant's own refusal (`503`
    with a reason code).

    Args:
        body (AskConnectorAssistantBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AskConnectorAssistantResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AskConnectorAssistantBody,
) -> Response[AskConnectorAssistantResponse200 | Error]:
    """Ask Zinn® from the site's wp-admin — called by the Zinn® Connector WordPress plugin.

     **Unauthenticated by session, authorised by the per-site connector token** issued at pairing. The
    answer comes from the same assistant as the dashboard, bound to the ONE site the token names: it
    reads that site (and public DNS, certificates, our knowledge base and catalogue), never the
    account's other sites, orders, invoices or tickets, and it offers no hosting change.

    ⛔ Nothing here changes the site. `proposals` are changes the assistant PREPARED inside WordPress
    (deactivate one active plugin, or re-save permalinks); the plugin shows each as a preview and makes
    it only when the admin presses Apply, with WordPress's own functions under that admin's capability
    (WordPress.org: nothing administers a site from outside it without the user's action). An unknown or
    revoked token is a `404`; an account not in good standing gets the assistant's own refusal (`503`
    with a reason code).

    Args:
        body (AskConnectorAssistantBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AskConnectorAssistantResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AskConnectorAssistantBody,
) -> AskConnectorAssistantResponse200 | Error | None:
    """Ask Zinn® from the site's wp-admin — called by the Zinn® Connector WordPress plugin.

     **Unauthenticated by session, authorised by the per-site connector token** issued at pairing. The
    answer comes from the same assistant as the dashboard, bound to the ONE site the token names: it
    reads that site (and public DNS, certificates, our knowledge base and catalogue), never the
    account's other sites, orders, invoices or tickets, and it offers no hosting change.

    ⛔ Nothing here changes the site. `proposals` are changes the assistant PREPARED inside WordPress
    (deactivate one active plugin, or re-save permalinks); the plugin shows each as a preview and makes
    it only when the admin presses Apply, with WordPress's own functions under that admin's capability
    (WordPress.org: nothing administers a site from outside it without the user's action). An unknown or
    revoked token is a `404`; an account not in good standing gets the assistant's own refusal (`503`
    with a reason code).

    Args:
        body (AskConnectorAssistantBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AskConnectorAssistantResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
