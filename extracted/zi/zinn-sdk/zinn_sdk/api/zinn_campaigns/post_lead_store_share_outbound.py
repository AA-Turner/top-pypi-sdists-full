from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_outbound_body import PostLeadStoreShareOutboundBody
from ...models.post_lead_store_share_outbound_project import PostLeadStoreShareOutboundProject
from ...models.post_lead_store_share_outbound_response_200 import PostLeadStoreShareOutboundResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareOutboundBody,
    project: PostLeadStoreShareOutboundProject,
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
        "url": "/v1/leadstore/share/outbound",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareOutboundResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareOutboundResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostLeadStoreShareOutboundResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareOutboundBody,
    project: PostLeadStoreShareOutboundProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundResponse200]:
    """A sister project hands V2 rows to mail from its house send pool (ZH job mail).

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (body hash in the
    signed material). V2 sends each accepted row from the project's own pool of house mailboxes (`zh` ->
    `zh_jobs`, 10 boxes on the ZH job domains) on the house ramp (10/day per box, 500/day per box by day
    42); rows wait and are released as limits rise, so the caller may push its whole backlog. Idempotent
    on `request_id` (a replay counts as `duplicate`; a replay of a `refused` row is judged again under
    today's rules, so a lead a later ruling made mailable can be re-offered). Checked at accept AND at
    send: the one shared suppression list (address or domain), legal/complaint desks (held always),
    never-mailable verdicts and customers of any project are `refused` with a reason; a person another
    brand mailed inside 28 days is queued with `not_before` = the other brand's FIRST mail + 28 days;
    its follow-ups never extend it (all projects). The other POOL of the same project (`zh_jobs` vs
    `zh_launch`) holds the row the same way, from that pool's first mail. A row with no country is never
    refused for it: a blank `zh_launch` country is judged per lead by its ccTLD, and an unknown country
    is sent. A `zh_market_*` row (ZH marketplace outreach, its own 10 boxes) carries its own rendered
    `steps` and `unsubscribe_url` and is sent verbatim. A replay of a queued or sent verbatim row with
    the SAME words (day, subject, text per step) but a new `html` part takes that html for the steps
    still to send (all outreach in its branded wrapper); any other replay stays a plain `duplicate`.
    Nothing is sent before the exact copy is approved. At most 1000 rows a call; the whole call is ONE
    transaction, so a `503 BUSY` holds none of it and the SAME rows are retried after `Retry-After`.

    Args:
        project (PostLeadStoreShareOutboundProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundResponse200]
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
    body: PostLeadStoreShareOutboundBody,
    project: PostLeadStoreShareOutboundProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundResponse200 | None:
    """A sister project hands V2 rows to mail from its house send pool (ZH job mail).

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (body hash in the
    signed material). V2 sends each accepted row from the project's own pool of house mailboxes (`zh` ->
    `zh_jobs`, 10 boxes on the ZH job domains) on the house ramp (10/day per box, 500/day per box by day
    42); rows wait and are released as limits rise, so the caller may push its whole backlog. Idempotent
    on `request_id` (a replay counts as `duplicate`; a replay of a `refused` row is judged again under
    today's rules, so a lead a later ruling made mailable can be re-offered). Checked at accept AND at
    send: the one shared suppression list (address or domain), legal/complaint desks (held always),
    never-mailable verdicts and customers of any project are `refused` with a reason; a person another
    brand mailed inside 28 days is queued with `not_before` = the other brand's FIRST mail + 28 days;
    its follow-ups never extend it (all projects). The other POOL of the same project (`zh_jobs` vs
    `zh_launch`) holds the row the same way, from that pool's first mail. A row with no country is never
    refused for it: a blank `zh_launch` country is judged per lead by its ccTLD, and an unknown country
    is sent. A `zh_market_*` row (ZH marketplace outreach, its own 10 boxes) carries its own rendered
    `steps` and `unsubscribe_url` and is sent verbatim. A replay of a queued or sent verbatim row with
    the SAME words (day, subject, text per step) but a new `html` part takes that html for the steps
    still to send (all outreach in its branded wrapper); any other replay stays a plain `duplicate`.
    Nothing is sent before the exact copy is approved. At most 1000 rows a call; the whole call is ONE
    transaction, so a `503 BUSY` holds none of it and the SAME rows are retried after `Retry-After`.

    Args:
        project (PostLeadStoreShareOutboundProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundResponse200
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
    body: PostLeadStoreShareOutboundBody,
    project: PostLeadStoreShareOutboundProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareOutboundResponse200]:
    """A sister project hands V2 rows to mail from its house send pool (ZH job mail).

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (body hash in the
    signed material). V2 sends each accepted row from the project's own pool of house mailboxes (`zh` ->
    `zh_jobs`, 10 boxes on the ZH job domains) on the house ramp (10/day per box, 500/day per box by day
    42); rows wait and are released as limits rise, so the caller may push its whole backlog. Idempotent
    on `request_id` (a replay counts as `duplicate`; a replay of a `refused` row is judged again under
    today's rules, so a lead a later ruling made mailable can be re-offered). Checked at accept AND at
    send: the one shared suppression list (address or domain), legal/complaint desks (held always),
    never-mailable verdicts and customers of any project are `refused` with a reason; a person another
    brand mailed inside 28 days is queued with `not_before` = the other brand's FIRST mail + 28 days;
    its follow-ups never extend it (all projects). The other POOL of the same project (`zh_jobs` vs
    `zh_launch`) holds the row the same way, from that pool's first mail. A row with no country is never
    refused for it: a blank `zh_launch` country is judged per lead by its ccTLD, and an unknown country
    is sent. A `zh_market_*` row (ZH marketplace outreach, its own 10 boxes) carries its own rendered
    `steps` and `unsubscribe_url` and is sent verbatim. A replay of a queued or sent verbatim row with
    the SAME words (day, subject, text per step) but a new `html` part takes that html for the steps
    still to send (all outreach in its branded wrapper); any other replay stays a plain `duplicate`.
    Nothing is sent before the exact copy is approved. At most 1000 rows a call; the whole call is ONE
    transaction, so a `503 BUSY` holds none of it and the SAME rows are retried after `Retry-After`.

    Args:
        project (PostLeadStoreShareOutboundProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareOutboundResponse200]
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
    body: PostLeadStoreShareOutboundBody,
    project: PostLeadStoreShareOutboundProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareOutboundResponse200 | None:
    """A sister project hands V2 rows to mail from its house send pool (ZH job mail).

     **Unauthenticated by design**, signed exactly like `/v1/leadstore/share/events` (body hash in the
    signed material). V2 sends each accepted row from the project's own pool of house mailboxes (`zh` ->
    `zh_jobs`, 10 boxes on the ZH job domains) on the house ramp (10/day per box, 500/day per box by day
    42); rows wait and are released as limits rise, so the caller may push its whole backlog. Idempotent
    on `request_id` (a replay counts as `duplicate`; a replay of a `refused` row is judged again under
    today's rules, so a lead a later ruling made mailable can be re-offered). Checked at accept AND at
    send: the one shared suppression list (address or domain), legal/complaint desks (held always),
    never-mailable verdicts and customers of any project are `refused` with a reason; a person another
    brand mailed inside 28 days is queued with `not_before` = the other brand's FIRST mail + 28 days;
    its follow-ups never extend it (all projects). The other POOL of the same project (`zh_jobs` vs
    `zh_launch`) holds the row the same way, from that pool's first mail. A row with no country is never
    refused for it: a blank `zh_launch` country is judged per lead by its ccTLD, and an unknown country
    is sent. A `zh_market_*` row (ZH marketplace outreach, its own 10 boxes) carries its own rendered
    `steps` and `unsubscribe_url` and is sent verbatim. A replay of a queued or sent verbatim row with
    the SAME words (day, subject, text per step) but a new `html` part takes that html for the steps
    still to send (all outreach in its branded wrapper); any other replay stays a plain `duplicate`.
    Nothing is sent before the exact copy is approved. At most 1000 rows a call; the whole call is ONE
    transaction, so a `503 BUSY` holds none of it and the SAME rows are retried after `Retry-After`.

    Args:
        project (PostLeadStoreShareOutboundProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareOutboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareOutboundResponse200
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
