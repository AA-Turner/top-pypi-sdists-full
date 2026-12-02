from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_run import ContentRun
from ...models.content_run_create import ContentRunCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ContentRunCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/runs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContentRun | Error | None:
    if response.status_code == 201:
        response_201 = ContentRun.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ContentRun | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunCreate,
) -> Response[ContentRun | Error]:
    """Start a multi-site posting run.

     Writes one article from the brief and places it on every site named, eight at a time. Answers **201
    immediately** with the run row — the work itself happens on the durable queue, and the run screen
    shows it progressing. Gated on `links.edit`, the same key as scheduling a post by hand, because that
    is what this creates.

    ⛔ `publish_policy` defaults to `draft_only`, so a request that omits it produces scheduled drafts
    and puts nothing live. `unattended` is the only value that publishes without a human, and it is the
    mode the durability guarantees are written for.

    ⛔ Every site id must belong to this organisation. A run naming a site that does not is refused whole
    with 422 rather than quietly posting to the rest — *"it only posted to some of them"* is not a state
    a customer can act on.

    Sites that cannot receive a post (suspended, a non-WordPress stack, transferred away) are recorded
    as `skipped` with a reason and do not stop the run.

    Args:
        body (ContentRunCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRun | Error]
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
    body: ContentRunCreate,
) -> ContentRun | Error | None:
    """Start a multi-site posting run.

     Writes one article from the brief and places it on every site named, eight at a time. Answers **201
    immediately** with the run row — the work itself happens on the durable queue, and the run screen
    shows it progressing. Gated on `links.edit`, the same key as scheduling a post by hand, because that
    is what this creates.

    ⛔ `publish_policy` defaults to `draft_only`, so a request that omits it produces scheduled drafts
    and puts nothing live. `unattended` is the only value that publishes without a human, and it is the
    mode the durability guarantees are written for.

    ⛔ Every site id must belong to this organisation. A run naming a site that does not is refused whole
    with 422 rather than quietly posting to the rest — *"it only posted to some of them"* is not a state
    a customer can act on.

    Sites that cannot receive a post (suspended, a non-WordPress stack, transferred away) are recorded
    as `skipped` with a reason and do not stop the run.

    Args:
        body (ContentRunCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRun | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunCreate,
) -> Response[ContentRun | Error]:
    """Start a multi-site posting run.

     Writes one article from the brief and places it on every site named, eight at a time. Answers **201
    immediately** with the run row — the work itself happens on the durable queue, and the run screen
    shows it progressing. Gated on `links.edit`, the same key as scheduling a post by hand, because that
    is what this creates.

    ⛔ `publish_policy` defaults to `draft_only`, so a request that omits it produces scheduled drafts
    and puts nothing live. `unattended` is the only value that publishes without a human, and it is the
    mode the durability guarantees are written for.

    ⛔ Every site id must belong to this organisation. A run naming a site that does not is refused whole
    with 422 rather than quietly posting to the rest — *"it only posted to some of them"* is not a state
    a customer can act on.

    Sites that cannot receive a post (suspended, a non-WordPress stack, transferred away) are recorded
    as `skipped` with a reason and do not stop the run.

    Args:
        body (ContentRunCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentRun | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ContentRunCreate,
) -> ContentRun | Error | None:
    """Start a multi-site posting run.

     Writes one article from the brief and places it on every site named, eight at a time. Answers **201
    immediately** with the run row — the work itself happens on the durable queue, and the run screen
    shows it progressing. Gated on `links.edit`, the same key as scheduling a post by hand, because that
    is what this creates.

    ⛔ `publish_policy` defaults to `draft_only`, so a request that omits it produces scheduled drafts
    and puts nothing live. `unattended` is the only value that publishes without a human, and it is the
    mode the durability guarantees are written for.

    ⛔ Every site id must belong to this organisation. A run naming a site that does not is refused whole
    with 422 rather than quietly posting to the rest — *"it only posted to some of them"* is not a state
    a customer can act on.

    Sites that cannot receive a post (suspended, a non-WordPress stack, transferred away) are recorded
    as `skipped` with a reason and do not stop the run.

    Args:
        body (ContentRunCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentRun | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
