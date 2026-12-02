from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_segment import CampaignSegment
from ...models.campaign_segment_write import CampaignSegmentWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CampaignSegmentWrite,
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
        "url": "/v1/campaigns/segments",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignSegment | Error | None:
    if response.status_code == 201:
        response_201 = CampaignSegment.from_dict(response.json())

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
) -> Response[CampaignSegment | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegment | Error]:
    """Save a new audience segment.

     The `definition` is a filter tree over the fields `GET /v1/campaigns/segments/fields` lists, and is
    validated on write — a definition that cannot be compiled cannot be stored, so a saved segment never
    explodes at send time in front of an operator who has already scheduled it.

    ⛔ An empty group (`{"op":"and","children":[]}`) is refused rather than treated as "everybody": a
    half-built segment must not silently mean the entire estate.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentWrite): ⛔ No `scope`. It is derived from the caller — staff get the
            platform scope, a reseller gets their own — and it is immutable after creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegment | Error]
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
    body: CampaignSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegment | Error | None:
    """Save a new audience segment.

     The `definition` is a filter tree over the fields `GET /v1/campaigns/segments/fields` lists, and is
    validated on write — a definition that cannot be compiled cannot be stored, so a saved segment never
    explodes at send time in front of an operator who has already scheduled it.

    ⛔ An empty group (`{"op":"and","children":[]}`) is refused rather than treated as "everybody": a
    half-built segment must not silently mean the entire estate.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentWrite): ⛔ No `scope`. It is derived from the caller — staff get the
            platform scope, a reseller gets their own — and it is immutable after creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegment | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CampaignSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegment | Error]:
    """Save a new audience segment.

     The `definition` is a filter tree over the fields `GET /v1/campaigns/segments/fields` lists, and is
    validated on write — a definition that cannot be compiled cannot be stored, so a saved segment never
    explodes at send time in front of an operator who has already scheduled it.

    ⛔ An empty group (`{"op":"and","children":[]}`) is refused rather than treated as "everybody": a
    half-built segment must not silently mean the entire estate.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentWrite): ⛔ No `scope`. It is derived from the caller — staff get the
            platform scope, a reseller gets their own — and it is immutable after creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegment | Error]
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
    body: CampaignSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegment | Error | None:
    """Save a new audience segment.

     The `definition` is a filter tree over the fields `GET /v1/campaigns/segments/fields` lists, and is
    validated on write — a definition that cannot be compiled cannot be stored, so a saved segment never
    explodes at send time in front of an operator who has already scheduled it.

    ⛔ An empty group (`{"op":"and","children":[]}`) is refused rather than treated as "everybody": a
    half-built segment must not silently mean the entire estate.

    Args:
        org_id (UUID | Unset):
        body (CampaignSegmentWrite): ⛔ No `scope`. It is derived from the caller — staff get the
            platform scope, a reseller gets their own — and it is immutable after creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegment | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
