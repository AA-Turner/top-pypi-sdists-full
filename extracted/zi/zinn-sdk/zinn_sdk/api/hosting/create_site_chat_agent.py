from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent import ChatAgent
from ...models.chat_agent_update import ChatAgentUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ChatAgentUpdate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/chat-agent".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ChatAgent | Error | None:
    if response.status_code == 200:
        response_200 = ChatAgent.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ChatAgent.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ChatAgent | Error]:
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
    body: ChatAgentUpdate | Unset = UNSET,
) -> Response[ChatAgent | Error]:
    """Switch on the chat agent for this site.

     Creates the agent, named after the site and pre-authorised for the site's own domains so the snippet
    works the moment it is pasted.

    ⛔ Refuses with 422 when the product has not been bought for this site, or when the account is not in
    good standing — two different refusals with two different remedies, told apart by the `code` in the
    error details (`not_purchased` / `not_in_good_standing`). A suspension is not cleared by credit, so
    that refusal deliberately offers no top-up.

    Calling it twice returns the existing agent with 200 rather than an error.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentUpdate | Unset): Any subset of the agent's settings. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgent | Error]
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
    body: ChatAgentUpdate | Unset = UNSET,
) -> ChatAgent | Error | None:
    """Switch on the chat agent for this site.

     Creates the agent, named after the site and pre-authorised for the site's own domains so the snippet
    works the moment it is pasted.

    ⛔ Refuses with 422 when the product has not been bought for this site, or when the account is not in
    good standing — two different refusals with two different remedies, told apart by the `code` in the
    error details (`not_purchased` / `not_in_good_standing`). A suspension is not cleared by credit, so
    that refusal deliberately offers no top-up.

    Calling it twice returns the existing agent with 200 rather than an error.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentUpdate | Unset): Any subset of the agent's settings. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgent | Error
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
    body: ChatAgentUpdate | Unset = UNSET,
) -> Response[ChatAgent | Error]:
    """Switch on the chat agent for this site.

     Creates the agent, named after the site and pre-authorised for the site's own domains so the snippet
    works the moment it is pasted.

    ⛔ Refuses with 422 when the product has not been bought for this site, or when the account is not in
    good standing — two different refusals with two different remedies, told apart by the `code` in the
    error details (`not_purchased` / `not_in_good_standing`). A suspension is not cleared by credit, so
    that refusal deliberately offers no top-up.

    Calling it twice returns the existing agent with 200 rather than an error.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentUpdate | Unset): Any subset of the agent's settings. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgent | Error]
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
    body: ChatAgentUpdate | Unset = UNSET,
) -> ChatAgent | Error | None:
    """Switch on the chat agent for this site.

     Creates the agent, named after the site and pre-authorised for the site's own domains so the snippet
    works the moment it is pasted.

    ⛔ Refuses with 422 when the product has not been bought for this site, or when the account is not in
    good standing — two different refusals with two different remedies, told apart by the `code` in the
    error details (`not_purchased` / `not_in_good_standing`). A suspension is not cleared by credit, so
    that refusal deliberately offers no top-up.

    Calling it twice returns the existing agent with 200 rather than an error.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ChatAgentUpdate | Unset): Any subset of the agent's settings. Every field is
            optional.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgent | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
