from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_outbound_hold_body import PostLeadStoreShareOutboundHoldBody
from ...models.post_lead_store_share_outbound_hold_project import PostLeadStoreShareOutboundHoldProject
from ...models.post_lead_store_share_outbound_hold_response_200 import PostLeadStoreShareOutboundHoldResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareOutboundHoldBody,
    project: PostLeadStoreShareOutboundHoldProject,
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
        "url": "/v1/leadstore/share/outbound/hold",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareOutboundHoldResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareOutboundHoldResponse200.from_dict(response.json())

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
) -> Response[Any | PostLeadStoreShareOutboundHoldResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundHoldBody,
    project: PostLeadStoreShareOutboundHoldProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundHoldResponse200]:
    """A sister project holds or releases requests it handed over, in bulk (reversible).

     Signed exactly like `/v1/leadstore/share/outbound`. `action: hold` (the default) keeps each named,
    still `queued` request of the calling project `queued` with reason `held` (in hand) or `held_unfed`
    (not yet fed) and stops its sequence enrolment, so no first mail goes out; nothing is deleted.
    `action: release` puts the row and the enrolment back exactly (due now). Unlike `/outbound/cancel`
    this is reversible. Rows of another project count as `not_found`; rows no longer `queued` (sent,
    replied, cancelled, refused) as `not_queued`; rows already in the asked state as `unchanged`, so a
    repeat changes 0. Audited (`leadstore.outbound.hold` / `leadstore.outbound.release`). At most 5000
    ids a call; one call per batch, never one per id (the share routes share the anonymous rate, 120
    requests a minute per caller).

    Args:
        project (PostLeadStoreShareOutboundHoldProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundHoldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundHoldResponse200]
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
    body: PostLeadStoreShareOutboundHoldBody,
    project: PostLeadStoreShareOutboundHoldProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundHoldResponse200 | None:
    """A sister project holds or releases requests it handed over, in bulk (reversible).

     Signed exactly like `/v1/leadstore/share/outbound`. `action: hold` (the default) keeps each named,
    still `queued` request of the calling project `queued` with reason `held` (in hand) or `held_unfed`
    (not yet fed) and stops its sequence enrolment, so no first mail goes out; nothing is deleted.
    `action: release` puts the row and the enrolment back exactly (due now). Unlike `/outbound/cancel`
    this is reversible. Rows of another project count as `not_found`; rows no longer `queued` (sent,
    replied, cancelled, refused) as `not_queued`; rows already in the asked state as `unchanged`, so a
    repeat changes 0. Audited (`leadstore.outbound.hold` / `leadstore.outbound.release`). At most 5000
    ids a call; one call per batch, never one per id (the share routes share the anonymous rate, 120
    requests a minute per caller).

    Args:
        project (PostLeadStoreShareOutboundHoldProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundHoldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundHoldResponse200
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
    body: PostLeadStoreShareOutboundHoldBody,
    project: PostLeadStoreShareOutboundHoldProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundHoldResponse200]:
    """A sister project holds or releases requests it handed over, in bulk (reversible).

     Signed exactly like `/v1/leadstore/share/outbound`. `action: hold` (the default) keeps each named,
    still `queued` request of the calling project `queued` with reason `held` (in hand) or `held_unfed`
    (not yet fed) and stops its sequence enrolment, so no first mail goes out; nothing is deleted.
    `action: release` puts the row and the enrolment back exactly (due now). Unlike `/outbound/cancel`
    this is reversible. Rows of another project count as `not_found`; rows no longer `queued` (sent,
    replied, cancelled, refused) as `not_queued`; rows already in the asked state as `unchanged`, so a
    repeat changes 0. Audited (`leadstore.outbound.hold` / `leadstore.outbound.release`). At most 5000
    ids a call; one call per batch, never one per id (the share routes share the anonymous rate, 120
    requests a minute per caller).

    Args:
        project (PostLeadStoreShareOutboundHoldProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundHoldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundHoldResponse200]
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
    body: PostLeadStoreShareOutboundHoldBody,
    project: PostLeadStoreShareOutboundHoldProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundHoldResponse200 | None:
    """A sister project holds or releases requests it handed over, in bulk (reversible).

     Signed exactly like `/v1/leadstore/share/outbound`. `action: hold` (the default) keeps each named,
    still `queued` request of the calling project `queued` with reason `held` (in hand) or `held_unfed`
    (not yet fed) and stops its sequence enrolment, so no first mail goes out; nothing is deleted.
    `action: release` puts the row and the enrolment back exactly (due now). Unlike `/outbound/cancel`
    this is reversible. Rows of another project count as `not_found`; rows no longer `queued` (sent,
    replied, cancelled, refused) as `not_queued`; rows already in the asked state as `unchanged`, so a
    repeat changes 0. Audited (`leadstore.outbound.hold` / `leadstore.outbound.release`). At most 5000
    ids a call; one call per batch, never one per id (the share routes share the anonymous rate, 120
    requests a minute per caller).

    Args:
        project (PostLeadStoreShareOutboundHoldProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundHoldBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundHoldResponse200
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
