from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_segment_preview import CampaignSegmentPreview
from ...models.campaign_segment_preview_request import CampaignSegmentPreviewRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CampaignSegmentPreviewRequest,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/segments/preview",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignSegmentPreview | Error | None:
    if response.status_code == 200:
        response_200 = CampaignSegmentPreview.from_dict(response.json())

        return response_200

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
) -> Response[CampaignSegmentPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentPreviewRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegmentPreview | Error]:
    """How many people this reaches, who they are, and who it leaves out.

     Pass either a `definition` (to preview an unsaved segment as you build it) or a `segment_id` —
    exactly one.

    ⛔ `total` is the TRUE recipient count and `sample` is a bounded illustration of it. They are
    different numbers and `truncated` says when: an operator who reads the sample size as the audience
    size sends thousands of emails believing they sent twenty.

    Every response carries all five skip counters whether or not any is non-zero, because a counter that
    disappears when it is zero is indistinguishable from a fence that never ran.
    `skipped_no_marketing_consent` will be large today: marketing is soft opt-in for people who are or
    were customers, and anyone else needs an explicit opt-in.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentPreviewRequest): Exactly one of `definition` or `segment_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegmentPreview | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentPreviewRequest,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegmentPreview | Error | None:
    """How many people this reaches, who they are, and who it leaves out.

     Pass either a `definition` (to preview an unsaved segment as you build it) or a `segment_id` —
    exactly one.

    ⛔ `total` is the TRUE recipient count and `sample` is a bounded illustration of it. They are
    different numbers and `truncated` says when: an operator who reads the sample size as the audience
    size sends thousands of emails believing they sent twenty.

    Every response carries all five skip counters whether or not any is non-zero, because a counter that
    disappears when it is zero is indistinguishable from a fence that never ran.
    `skipped_no_marketing_consent` will be large today: marketing is soft opt-in for people who are or
    were customers, and anyone else needs an explicit opt-in.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentPreviewRequest): Exactly one of `definition` or `segment_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegmentPreview | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentPreviewRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegmentPreview | Error]:
    """How many people this reaches, who they are, and who it leaves out.

     Pass either a `definition` (to preview an unsaved segment as you build it) or a `segment_id` —
    exactly one.

    ⛔ `total` is the TRUE recipient count and `sample` is a bounded illustration of it. They are
    different numbers and `truncated` says when: an operator who reads the sample size as the audience
    size sends thousands of emails believing they sent twenty.

    Every response carries all five skip counters whether or not any is non-zero, because a counter that
    disappears when it is zero is indistinguishable from a fence that never ran.
    `skipped_no_marketing_consent` will be large today: marketing is soft opt-in for people who are or
    were customers, and anyone else needs an explicit opt-in.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentPreviewRequest): Exactly one of `definition` or `segment_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegmentPreview | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentPreviewRequest,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegmentPreview | Error | None:
    """How many people this reaches, who they are, and who it leaves out.

     Pass either a `definition` (to preview an unsaved segment as you build it) or a `segment_id` —
    exactly one.

    ⛔ `total` is the TRUE recipient count and `sample` is a bounded illustration of it. They are
    different numbers and `truncated` says when: an operator who reads the sample size as the audience
    size sends thousands of emails believing they sent twenty.

    Every response carries all five skip counters whether or not any is non-zero, because a counter that
    disappears when it is zero is indistinguishable from a fence that never ran.
    `skipped_no_marketing_consent` will be large today: marketing is soft opt-in for people who are or
    were customers, and anyone else needs an explicit opt-in.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentPreviewRequest): Exactly one of `definition` or `segment_id`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegmentPreview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
