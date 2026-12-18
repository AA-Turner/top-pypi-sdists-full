from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_outbound_check_body import PostLeadStoreShareOutboundCheckBody
from ...models.post_lead_store_share_outbound_check_project import PostLeadStoreShareOutboundCheckProject
from ...models.post_lead_store_share_outbound_check_response_200 import PostLeadStoreShareOutboundCheckResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareOutboundCheckBody,
    project: PostLeadStoreShareOutboundCheckProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/leadstore/share/outbound/check",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareOutboundCheckResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareOutboundCheckResponse200.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostLeadStoreShareOutboundCheckResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundCheckBody,
    project: PostLeadStoreShareOutboundCheckProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundCheckResponse200]:
    """A sister project asks what V2 would answer for each lead BEFORE it pushes it.

     Signed exactly like `/v1/leadstore/share/outbound/cancel`. Read-only: nothing is stored, queued or
    refused, so it is not audited. Each row is judged with the push intake's rules (suppression and
    legal desks, the zh_launch country rule) and then the feed's, in their order: `duplicate_person`
    (already a lead of that pool, already queued or sent for this project, or twice in this batch),
    `not_importable` (the import's own offline verdicts, such as a refused country). A lead of another
    V2 pool is `ok`: the feed holds it until 7 days after that thread's last mail, then sends it as this
    pool's own (never refused). `ok` means V2 would take it today; the push and the feed still judge
    every row. At most 5000 rows.

    Args:
        project (PostLeadStoreShareOutboundCheckProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundCheckResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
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
    body: PostLeadStoreShareOutboundCheckBody,
    project: PostLeadStoreShareOutboundCheckProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundCheckResponse200 | None:
    """A sister project asks what V2 would answer for each lead BEFORE it pushes it.

     Signed exactly like `/v1/leadstore/share/outbound/cancel`. Read-only: nothing is stored, queued or
    refused, so it is not audited. Each row is judged with the push intake's rules (suppression and
    legal desks, the zh_launch country rule) and then the feed's, in their order: `duplicate_person`
    (already a lead of that pool, already queued or sent for this project, or twice in this batch),
    `not_importable` (the import's own offline verdicts, such as a refused country). A lead of another
    V2 pool is `ok`: the feed holds it until 7 days after that thread's last mail, then sends it as this
    pool's own (never refused). `ok` means V2 would take it today; the push and the feed still judge
    every row. At most 5000 rows.

    Args:
        project (PostLeadStoreShareOutboundCheckProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundCheckResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundCheckBody,
    project: PostLeadStoreShareOutboundCheckProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundCheckResponse200]:
    """A sister project asks what V2 would answer for each lead BEFORE it pushes it.

     Signed exactly like `/v1/leadstore/share/outbound/cancel`. Read-only: nothing is stored, queued or
    refused, so it is not audited. Each row is judged with the push intake's rules (suppression and
    legal desks, the zh_launch country rule) and then the feed's, in their order: `duplicate_person`
    (already a lead of that pool, already queued or sent for this project, or twice in this batch),
    `not_importable` (the import's own offline verdicts, such as a refused country). A lead of another
    V2 pool is `ok`: the feed holds it until 7 days after that thread's last mail, then sends it as this
    pool's own (never refused). `ok` means V2 would take it today; the push and the feed still judge
    every row. At most 5000 rows.

    Args:
        project (PostLeadStoreShareOutboundCheckProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundCheckResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundCheckBody,
    project: PostLeadStoreShareOutboundCheckProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundCheckResponse200 | None:
    """A sister project asks what V2 would answer for each lead BEFORE it pushes it.

     Signed exactly like `/v1/leadstore/share/outbound/cancel`. Read-only: nothing is stored, queued or
    refused, so it is not audited. Each row is judged with the push intake's rules (suppression and
    legal desks, the zh_launch country rule) and then the feed's, in their order: `duplicate_person`
    (already a lead of that pool, already queued or sent for this project, or twice in this batch),
    `not_importable` (the import's own offline verdicts, such as a refused country). A lead of another
    V2 pool is `ok`: the feed holds it until 7 days after that thread's last mail, then sends it as this
    pool's own (never refused). `ok` means V2 would take it today; the push and the feed still judge
    every row. At most 5000 rows.

    Args:
        project (PostLeadStoreShareOutboundCheckProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCheckBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundCheckResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
