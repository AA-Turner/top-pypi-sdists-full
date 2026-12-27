from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_outbound_cancel_body import PostLeadStoreShareOutboundCancelBody
from ...models.post_lead_store_share_outbound_cancel_project import PostLeadStoreShareOutboundCancelProject
from ...models.post_lead_store_share_outbound_cancel_response_200 import PostLeadStoreShareOutboundCancelResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareOutboundCancelBody,
    project: PostLeadStoreShareOutboundCancelProject,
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
        "url": "/v1/leadstore/share/outbound/cancel",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareOutboundCancelResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareOutboundCancelResponse200.from_dict(response.json())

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
) -> Response[Any | PostLeadStoreShareOutboundCancelResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundCancelBody,
    project: PostLeadStoreShareOutboundCancelProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundCancelResponse200]:
    """A sister project cancels requests it handed over; unsent steps stop.

     Signed exactly like `/v1/leadstore/share/outbound` (body hash in the signed material). Each named
    `request_id` of the calling project that is still `queued` or `sent` becomes `cancelled` (with
    `reason`, default `cancelled`) and every sequence step not yet sent stops; a step already sent is
    not recalled. Rows of another project, unknown ids and rows already ended or cancelled are left as
    they are and counted `unchanged`, so a repeat call cancels 0. The reasons `unsubscribed`,
    `complained`, `opt_out` and `erased` are a person's own request: the address of every named row,
    ended rows included, also goes on the shared stop list for all projects. Any other reason never
    does. A later reply on a cancelled row is still reported through `/outbound/status`. Audited
    (`leadstore.outbound.cancel`). At most 5000 ids.

    Args:
        project (PostLeadStoreShareOutboundCancelProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCancelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundCancelResponse200]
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
    body: PostLeadStoreShareOutboundCancelBody,
    project: PostLeadStoreShareOutboundCancelProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundCancelResponse200 | None:
    """A sister project cancels requests it handed over; unsent steps stop.

     Signed exactly like `/v1/leadstore/share/outbound` (body hash in the signed material). Each named
    `request_id` of the calling project that is still `queued` or `sent` becomes `cancelled` (with
    `reason`, default `cancelled`) and every sequence step not yet sent stops; a step already sent is
    not recalled. Rows of another project, unknown ids and rows already ended or cancelled are left as
    they are and counted `unchanged`, so a repeat call cancels 0. The reasons `unsubscribed`,
    `complained`, `opt_out` and `erased` are a person's own request: the address of every named row,
    ended rows included, also goes on the shared stop list for all projects. Any other reason never
    does. A later reply on a cancelled row is still reported through `/outbound/status`. Audited
    (`leadstore.outbound.cancel`). At most 5000 ids.

    Args:
        project (PostLeadStoreShareOutboundCancelProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCancelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundCancelResponse200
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
    body: PostLeadStoreShareOutboundCancelBody,
    project: PostLeadStoreShareOutboundCancelProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundCancelResponse200]:
    """A sister project cancels requests it handed over; unsent steps stop.

     Signed exactly like `/v1/leadstore/share/outbound` (body hash in the signed material). Each named
    `request_id` of the calling project that is still `queued` or `sent` becomes `cancelled` (with
    `reason`, default `cancelled`) and every sequence step not yet sent stops; a step already sent is
    not recalled. Rows of another project, unknown ids and rows already ended or cancelled are left as
    they are and counted `unchanged`, so a repeat call cancels 0. The reasons `unsubscribed`,
    `complained`, `opt_out` and `erased` are a person's own request: the address of every named row,
    ended rows included, also goes on the shared stop list for all projects. Any other reason never
    does. A later reply on a cancelled row is still reported through `/outbound/status`. Audited
    (`leadstore.outbound.cancel`). At most 5000 ids.

    Args:
        project (PostLeadStoreShareOutboundCancelProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCancelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundCancelResponse200]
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
    body: PostLeadStoreShareOutboundCancelBody,
    project: PostLeadStoreShareOutboundCancelProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundCancelResponse200 | None:
    """A sister project cancels requests it handed over; unsent steps stop.

     Signed exactly like `/v1/leadstore/share/outbound` (body hash in the signed material). Each named
    `request_id` of the calling project that is still `queued` or `sent` becomes `cancelled` (with
    `reason`, default `cancelled`) and every sequence step not yet sent stops; a step already sent is
    not recalled. Rows of another project, unknown ids and rows already ended or cancelled are left as
    they are and counted `unchanged`, so a repeat call cancels 0. The reasons `unsubscribed`,
    `complained`, `opt_out` and `erased` are a person's own request: the address of every named row,
    ended rows included, also goes on the shared stop list for all projects. Any other reason never
    does. A later reply on a cancelled row is still reported through `/outbound/status`. Audited
    (`leadstore.outbound.cancel`). At most 5000 ids.

    Args:
        project (PostLeadStoreShareOutboundCancelProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundCancelBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundCancelResponse200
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
