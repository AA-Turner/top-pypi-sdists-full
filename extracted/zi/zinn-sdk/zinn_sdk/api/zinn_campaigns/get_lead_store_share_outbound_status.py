from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_lead_store_share_outbound_status_project import GetLeadStoreShareOutboundStatusProject
from ...models.get_lead_store_share_outbound_status_response_200 import GetLeadStoreShareOutboundStatusResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    project: GetLeadStoreShareOutboundStatusProject,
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
        "url": "/v1/leadstore/share/outbound/status",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | GetLeadStoreShareOutboundStatusResponse200 | None:
    if response.status_code == 200:
        response_200 = GetLeadStoreShareOutboundStatusResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 403:
        response_403 = cast(Any, None)
        return response_403

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | GetLeadStoreShareOutboundStatusResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundStatusProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundStatusResponse200]:
    """A sister project reads back the state of each row it handed over, by change.

     Signed like the feed (no body hash). Keyset on the last change, oldest first: pass `next` back as
    `since` to read only what changed. `state` is queued, sent, replied, bounced, unsubscribed,
    complained, refused or cancelled; bounces, complaints and unsubscribes also land in the shared
    suppression list read through `/v1/leadstore/share/feed`. A reply, bounce or unsubscribe heard on a
    pooled box moves that person's newest open request (the same `request_id`) to `replied`, `bounced`
    or `unsubscribed`; for `replied`, `message_id` is the reply's own Message-ID. Replies are answered
    from the ZH staff inbox (forwarding per box).

    Args:
        project (GetLeadStoreShareOutboundStatusProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundStatusResponse200]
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
    project: GetLeadStoreShareOutboundStatusProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundStatusResponse200 | None:
    """A sister project reads back the state of each row it handed over, by change.

     Signed like the feed (no body hash). Keyset on the last change, oldest first: pass `next` back as
    `since` to read only what changed. `state` is queued, sent, replied, bounced, unsubscribed,
    complained, refused or cancelled; bounces, complaints and unsubscribes also land in the shared
    suppression list read through `/v1/leadstore/share/feed`. A reply, bounce or unsubscribe heard on a
    pooled box moves that person's newest open request (the same `request_id`) to `replied`, `bounced`
    or `unsubscribed`; for `replied`, `message_id` is the reply's own Message-ID. Replies are answered
    from the ZH staff inbox (forwarding per box).

    Args:
        project (GetLeadStoreShareOutboundStatusProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundStatusResponse200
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
    project: GetLeadStoreShareOutboundStatusProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundStatusResponse200]:
    """A sister project reads back the state of each row it handed over, by change.

     Signed like the feed (no body hash). Keyset on the last change, oldest first: pass `next` back as
    `since` to read only what changed. `state` is queued, sent, replied, bounced, unsubscribed,
    complained, refused or cancelled; bounces, complaints and unsubscribes also land in the shared
    suppression list read through `/v1/leadstore/share/feed`. A reply, bounce or unsubscribe heard on a
    pooled box moves that person's newest open request (the same `request_id`) to `replied`, `bounced`
    or `unsubscribed`; for `replied`, `message_id` is the reply's own Message-ID. Replies are answered
    from the ZH staff inbox (forwarding per box).

    Args:
        project (GetLeadStoreShareOutboundStatusProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundStatusResponse200]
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
    project: GetLeadStoreShareOutboundStatusProject,
    since: str | Unset = UNSET,
    limit: int | Unset = 1000,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundStatusResponse200 | None:
    """A sister project reads back the state of each row it handed over, by change.

     Signed like the feed (no body hash). Keyset on the last change, oldest first: pass `next` back as
    `since` to read only what changed. `state` is queued, sent, replied, bounced, unsubscribed,
    complained, refused or cancelled; bounces, complaints and unsubscribes also land in the shared
    suppression list read through `/v1/leadstore/share/feed`. A reply, bounce or unsubscribe heard on a
    pooled box moves that person's newest open request (the same `request_id`) to `replied`, `bounced`
    or `unsubscribed`; for `replied`, `message_id` is the reply's own Message-ID. Replies are answered
    from the ZH staff inbox (forwarding per box).

    Args:
        project (GetLeadStoreShareOutboundStatusProject):
        since (str | Unset):
        limit (int | Unset):  Default: 1000.
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundStatusResponse200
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
