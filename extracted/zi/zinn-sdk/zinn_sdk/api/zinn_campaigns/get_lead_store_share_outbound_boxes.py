from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_lead_store_share_outbound_boxes_project import GetLeadStoreShareOutboundBoxesProject
from ...models.get_lead_store_share_outbound_boxes_response_200 import GetLeadStoreShareOutboundBoxesResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    project: GetLeadStoreShareOutboundBoxesProject,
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
        "method": "get",
        "url": "/v1/leadstore/share/outbound/boxes",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | GetLeadStoreShareOutboundBoxesResponse200 | None:
    if response.status_code == 200:
        response_200 = GetLeadStoreShareOutboundBoxesResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Any | GetLeadStoreShareOutboundBoxesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundBoxesProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundBoxesResponse200]:
    """A sister project reads the health and warm-up score of every V2 sender box serving it.

     Signed exactly like `/v1/leadstore/share/outbound/room` (no body). Every platform box in the signing
    project's pools (`zh`: zh_market, zh_launch, zh_jobs, zh_claims, zh_gambling; `launch`: launch_dir),
    paused and unverified ones included, with `daily_limit` (its prospect limit today as the sender
    reads it: warm-up ramp, spam-rate gate, reserve; 0 when it cannot send), `sent_today` (prospect mail
    sent since UTC midnight) and `warmup_score` 0-100, DERIVED from what V2 measures: the lowest of
    `score_parts` (`ramp` = ramp limit / full target; `inbox_placement` = warm-up mail seen outside spam
    over 7 days, from 10 seen; `bounces` = 100 - 1000 x the 7-day prospect hard-bounce rate, from 20
    attempts; `spam_complaints` = 100 - ppm/75 of the domain's fresh Google Postmaster spam rate). A
    part with no sample is `null` and not counted. A box that cannot send scores 0 and `status` says
    why. Read-only.

    Args:
        project (GetLeadStoreShareOutboundBoxesProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundBoxesResponse200]
    """

    kwargs = _get_kwargs(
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
    project: GetLeadStoreShareOutboundBoxesProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundBoxesResponse200 | None:
    """A sister project reads the health and warm-up score of every V2 sender box serving it.

     Signed exactly like `/v1/leadstore/share/outbound/room` (no body). Every platform box in the signing
    project's pools (`zh`: zh_market, zh_launch, zh_jobs, zh_claims, zh_gambling; `launch`: launch_dir),
    paused and unverified ones included, with `daily_limit` (its prospect limit today as the sender
    reads it: warm-up ramp, spam-rate gate, reserve; 0 when it cannot send), `sent_today` (prospect mail
    sent since UTC midnight) and `warmup_score` 0-100, DERIVED from what V2 measures: the lowest of
    `score_parts` (`ramp` = ramp limit / full target; `inbox_placement` = warm-up mail seen outside spam
    over 7 days, from 10 seen; `bounces` = 100 - 1000 x the 7-day prospect hard-bounce rate, from 20
    attempts; `spam_complaints` = 100 - ppm/75 of the domain's fresh Google Postmaster spam rate). A
    part with no sample is `null` and not counted. A box that cannot send scores 0 and `status` says
    why. Read-only.

    Args:
        project (GetLeadStoreShareOutboundBoxesProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundBoxesResponse200
    """

    return sync_detailed(
        client=client,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundBoxesProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | GetLeadStoreShareOutboundBoxesResponse200]:
    """A sister project reads the health and warm-up score of every V2 sender box serving it.

     Signed exactly like `/v1/leadstore/share/outbound/room` (no body). Every platform box in the signing
    project's pools (`zh`: zh_market, zh_launch, zh_jobs, zh_claims, zh_gambling; `launch`: launch_dir),
    paused and unverified ones included, with `daily_limit` (its prospect limit today as the sender
    reads it: warm-up ramp, spam-rate gate, reserve; 0 when it cannot send), `sent_today` (prospect mail
    sent since UTC midnight) and `warmup_score` 0-100, DERIVED from what V2 measures: the lowest of
    `score_parts` (`ramp` = ramp limit / full target; `inbox_placement` = warm-up mail seen outside spam
    over 7 days, from 10 seen; `bounces` = 100 - 1000 x the 7-day prospect hard-bounce rate, from 20
    attempts; `spam_complaints` = 100 - ppm/75 of the domain's fresh Google Postmaster spam rate). A
    part with no sample is `null` and not counted. A box that cannot send scores 0 and `status` says
    why. Read-only.

    Args:
        project (GetLeadStoreShareOutboundBoxesProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | GetLeadStoreShareOutboundBoxesResponse200]
    """

    kwargs = _get_kwargs(
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project: GetLeadStoreShareOutboundBoxesProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | GetLeadStoreShareOutboundBoxesResponse200 | None:
    """A sister project reads the health and warm-up score of every V2 sender box serving it.

     Signed exactly like `/v1/leadstore/share/outbound/room` (no body). Every platform box in the signing
    project's pools (`zh`: zh_market, zh_launch, zh_jobs, zh_claims, zh_gambling; `launch`: launch_dir),
    paused and unverified ones included, with `daily_limit` (its prospect limit today as the sender
    reads it: warm-up ramp, spam-rate gate, reserve; 0 when it cannot send), `sent_today` (prospect mail
    sent since UTC midnight) and `warmup_score` 0-100, DERIVED from what V2 measures: the lowest of
    `score_parts` (`ramp` = ramp limit / full target; `inbox_placement` = warm-up mail seen outside spam
    over 7 days, from 10 seen; `bounces` = 100 - 1000 x the 7-day prospect hard-bounce rate, from 20
    attempts; `spam_complaints` = 100 - ppm/75 of the domain's fresh Google Postmaster spam rate). A
    part with no sample is `null` and not counted. A box that cannot send scores 0 and `status` says
    why. Read-only.

    Args:
        project (GetLeadStoreShareOutboundBoxesProject):
        x_share_timestamp (str):
        x_share_signature (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | GetLeadStoreShareOutboundBoxesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
