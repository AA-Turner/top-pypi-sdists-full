from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent_source_create import ChatAgentSourceCreate
from ...models.chat_agent_source_run import ChatAgentSourceRun
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: ChatAgentSourceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/chat-agent/sources".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatAgentSourceRun | Error | None:
    if response.status_code == 201:
        response_201 = ChatAgentSourceRun.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ChatAgentSourceRun | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentSourceCreate,
) -> Response[ChatAgentSourceRun | Error]:
    """Tell the agent what to read, and read it now.

     Three kinds of source, and the first is the one no other host can offer.

    `hosted_files` reads the site's pages **straight off the box we host it on** — no crawl, no rate
    limit, no robots.txt, and no page missed because nothing links to it. It is available only on our
    own fleet; on a platform we do not run, this returns a source in state `failed` saying so in as many
    words rather than quietly falling back.

    `crawl` fetches pages over HTTP from an address you give and follows same-site links. It works
    anywhere, including sites we do not host.

    `manual` is text you type — opening hours, a returns policy, an FAQ.

    `qa` is one question and the answer you want given. It wins over page text when a visitor asks the
    same thing.

    Indexing runs immediately and the response says how many pages were read and whether it stopped at a
    ceiling. `truncated` is present when it did.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentSourceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentSourceRun | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentSourceCreate,
) -> ChatAgentSourceRun | Error | None:
    """Tell the agent what to read, and read it now.

     Three kinds of source, and the first is the one no other host can offer.

    `hosted_files` reads the site's pages **straight off the box we host it on** — no crawl, no rate
    limit, no robots.txt, and no page missed because nothing links to it. It is available only on our
    own fleet; on a platform we do not run, this returns a source in state `failed` saying so in as many
    words rather than quietly falling back.

    `crawl` fetches pages over HTTP from an address you give and follows same-site links. It works
    anywhere, including sites we do not host.

    `manual` is text you type — opening hours, a returns policy, an FAQ.

    `qa` is one question and the answer you want given. It wins over page text when a visitor asks the
    same thing.

    Indexing runs immediately and the response says how many pages were read and whether it stopped at a
    ceiling. `truncated` is present when it did.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentSourceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentSourceRun | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentSourceCreate,
) -> Response[ChatAgentSourceRun | Error]:
    """Tell the agent what to read, and read it now.

     Three kinds of source, and the first is the one no other host can offer.

    `hosted_files` reads the site's pages **straight off the box we host it on** — no crawl, no rate
    limit, no robots.txt, and no page missed because nothing links to it. It is available only on our
    own fleet; on a platform we do not run, this returns a source in state `failed` saying so in as many
    words rather than quietly falling back.

    `crawl` fetches pages over HTTP from an address you give and follows same-site links. It works
    anywhere, including sites we do not host.

    `manual` is text you type — opening hours, a returns policy, an FAQ.

    `qa` is one question and the answer you want given. It wins over page text when a visitor asks the
    same thing.

    Indexing runs immediately and the response says how many pages were read and whether it stopped at a
    ceiling. `truncated` is present when it did.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentSourceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentSourceRun | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentSourceCreate,
) -> ChatAgentSourceRun | Error | None:
    """Tell the agent what to read, and read it now.

     Three kinds of source, and the first is the one no other host can offer.

    `hosted_files` reads the site's pages **straight off the box we host it on** — no crawl, no rate
    limit, no robots.txt, and no page missed because nothing links to it. It is available only on our
    own fleet; on a platform we do not run, this returns a source in state `failed` saying so in as many
    words rather than quietly falling back.

    `crawl` fetches pages over HTTP from an address you give and follows same-site links. It works
    anywhere, including sites we do not host.

    `manual` is text you type — opening hours, a returns policy, an FAQ.

    `qa` is one question and the answer you want given. It wins over page text when a visitor asks the
    same thing.

    Indexing runs immediately and the response says how many pages were read and whether it stopped at a
    ceiling. `truncated` is present when it did.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentSourceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentSourceRun | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
