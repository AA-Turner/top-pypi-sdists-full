from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_lead_store_share_feed_project import GetLeadStoreShareFeedProject
from ...models.get_lead_store_share_feed_response_200 import GetLeadStoreShareFeedResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    project: GetLeadStoreShareFeedProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params["since"] = since

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/leadstore/share/feed",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | GetLeadStoreShareFeedResponse200 | None:
    if response.status_code == 200:
        response_200 = GetLeadStoreShareFeedResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | GetLeadStoreShareFeedResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareFeedProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareFeedResponse200]:
    """One page of the shared lead store's down-feed for a sister project.

     **Unauthenticated by design** — the callers are Zinn Hub® and LAUNCH (other hosts), and an HMAC-
    SHA256 over `"<ts>\\n<path>\\n<query>"` with that pair's ONE share secret *is* the authentication.
    Returns the leads that project may mail: never a customer of any project, never the project's own
    leads, never a row licensed for another project's own use. `suppressed` lists every opt-out hash
    added since the cursor, so a suppression in any project reaches every project. `not_before` carries
    the 28-day cross-brand gap (from the other brand's FIRST mail; follow-ups do not extend it). The
    cursor is opaque: send back `next` until it is null, then keep `resume` for the next pull. An
    unreadable cursor restarts from the beginning.

    Args:
        project (GetLeadStoreShareFeedProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareFeedResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareFeedProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareFeedResponse200 | None:
    """One page of the shared lead store's down-feed for a sister project.

     **Unauthenticated by design** — the callers are Zinn Hub® and LAUNCH (other hosts), and an HMAC-
    SHA256 over `"<ts>\\n<path>\\n<query>"` with that pair's ONE share secret *is* the authentication.
    Returns the leads that project may mail: never a customer of any project, never the project's own
    leads, never a row licensed for another project's own use. `suppressed` lists every opt-out hash
    added since the cursor, so a suppression in any project reaches every project. `not_before` carries
    the 28-day cross-brand gap (from the other brand's FIRST mail; follow-ups do not extend it). The
    cursor is opaque: send back `next` until it is null, then keep `resume` for the next pull. An
    unreadable cursor restarts from the beginning.

    Args:
        project (GetLeadStoreShareFeedProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareFeedResponse200
    """

    return sync_detailed(
        client=client,
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareFeedProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareFeedResponse200]:
    """One page of the shared lead store's down-feed for a sister project.

     **Unauthenticated by design** — the callers are Zinn Hub® and LAUNCH (other hosts), and an HMAC-
    SHA256 over `"<ts>\\n<path>\\n<query>"` with that pair's ONE share secret *is* the authentication.
    Returns the leads that project may mail: never a customer of any project, never the project's own
    leads, never a row licensed for another project's own use. `suppressed` lists every opt-out hash
    added since the cursor, so a suppression in any project reaches every project. `not_before` carries
    the 28-day cross-brand gap (from the other brand's FIRST mail; follow-ups do not extend it). The
    cursor is opaque: send back `next` until it is null, then keep `resume` for the next pull. An
    unreadable cursor restarts from the beginning.

    Args:
        project (GetLeadStoreShareFeedProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareFeedResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        since=since,
        limit=limit,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareFeedProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareFeedResponse200 | None:
    """One page of the shared lead store's down-feed for a sister project.

     **Unauthenticated by design** — the callers are Zinn Hub® and LAUNCH (other hosts), and an HMAC-
    SHA256 over `"<ts>\\n<path>\\n<query>"` with that pair's ONE share secret *is* the authentication.
    Returns the leads that project may mail: never a customer of any project, never the project's own
    leads, never a row licensed for another project's own use. `suppressed` lists every opt-out hash
    added since the cursor, so a suppression in any project reaches every project. `not_before` carries
    the 28-day cross-brand gap (from the other brand's FIRST mail; follow-ups do not extend it). The
    cursor is opaque: send back `next` until it is null, then keep `resume` for the next pull. An
    unreadable cursor restarts from the beginning.

    Args:
        project (GetLeadStoreShareFeedProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareFeedResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            project=project,
            since=since,
            limit=limit,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
