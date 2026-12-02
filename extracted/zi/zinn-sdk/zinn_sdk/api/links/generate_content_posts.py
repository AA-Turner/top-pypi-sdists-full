from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_post_generate import ContentPostGenerate
from ...models.error import Error
from ...models.generate_content_posts_response_201 import GenerateContentPostsResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: ContentPostGenerate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/posts/generate",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GenerateContentPostsResponse201 | None:
    if response.status_code == 201:
        response_201 = GenerateContentPostsResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GenerateContentPostsResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentPostGenerate,
) -> Response[Error | GenerateContentPostsResponse201]:
    """Write article drafts with the model.

     Turns a brief into DRAFT posts in the organisation's own content library, with the customer's
    anchors placed inside them. ⛔ It never schedules and never publishes — the drafts sit in the library
    until somebody reads them and creates a placement, which is the same line the hand-written path
    already draws.

    Gated on `links.edit`, the same key as writing a post by hand, because that is what this is. Every
    call is metered on the caller's own organisation — BYO key, then credits, then the included
    allowance — and is refused with a sentence naming what would clear it if none of the three can pay.

    ⛔ Anchors are placed VERBATIM and verified after generation. Any the model altered or dropped are
    named in the draft's `notes`, which the customer reads before scheduling — the platform never
    silently re-prompts (it would spend their money again) and never silently accepts (it would place a
    campaign they did not ask for).

    Args:
        body (ContentPostGenerate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GenerateContentPostsResponse201]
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
    body: ContentPostGenerate,
) -> Error | GenerateContentPostsResponse201 | None:
    """Write article drafts with the model.

     Turns a brief into DRAFT posts in the organisation's own content library, with the customer's
    anchors placed inside them. ⛔ It never schedules and never publishes — the drafts sit in the library
    until somebody reads them and creates a placement, which is the same line the hand-written path
    already draws.

    Gated on `links.edit`, the same key as writing a post by hand, because that is what this is. Every
    call is metered on the caller's own organisation — BYO key, then credits, then the included
    allowance — and is refused with a sentence naming what would clear it if none of the three can pay.

    ⛔ Anchors are placed VERBATIM and verified after generation. Any the model altered or dropped are
    named in the draft's `notes`, which the customer reads before scheduling — the platform never
    silently re-prompts (it would spend their money again) and never silently accepts (it would place a
    campaign they did not ask for).

    Args:
        body (ContentPostGenerate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GenerateContentPostsResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentPostGenerate,
) -> Response[Error | GenerateContentPostsResponse201]:
    """Write article drafts with the model.

     Turns a brief into DRAFT posts in the organisation's own content library, with the customer's
    anchors placed inside them. ⛔ It never schedules and never publishes — the drafts sit in the library
    until somebody reads them and creates a placement, which is the same line the hand-written path
    already draws.

    Gated on `links.edit`, the same key as writing a post by hand, because that is what this is. Every
    call is metered on the caller's own organisation — BYO key, then credits, then the included
    allowance — and is refused with a sentence naming what would clear it if none of the three can pay.

    ⛔ Anchors are placed VERBATIM and verified after generation. Any the model altered or dropped are
    named in the draft's `notes`, which the customer reads before scheduling — the platform never
    silently re-prompts (it would spend their money again) and never silently accepts (it would place a
    campaign they did not ask for).

    Args:
        body (ContentPostGenerate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GenerateContentPostsResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContentPostGenerate,
) -> Error | GenerateContentPostsResponse201 | None:
    """Write article drafts with the model.

     Turns a brief into DRAFT posts in the organisation's own content library, with the customer's
    anchors placed inside them. ⛔ It never schedules and never publishes — the drafts sit in the library
    until somebody reads them and creates a placement, which is the same line the hand-written path
    already draws.

    Gated on `links.edit`, the same key as writing a post by hand, because that is what this is. Every
    call is metered on the caller's own organisation — BYO key, then credits, then the included
    allowance — and is refused with a sentence naming what would clear it if none of the three can pay.

    ⛔ Anchors are placed VERBATIM and verified after generation. Any the model altered or dropped are
    named in the draft's `notes`, which the customer reads before scheduling — the platform never
    silently re-prompts (it would spend their money again) and never silently accepts (it would place a
    campaign they did not ask for).

    Args:
        body (ContentPostGenerate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GenerateContentPostsResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
