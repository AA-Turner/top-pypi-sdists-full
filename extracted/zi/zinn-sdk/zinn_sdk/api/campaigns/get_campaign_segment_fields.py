from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_segment_fields import CampaignSegmentFields
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/campaigns/segments/fields",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignSegmentFields | Error | None:
    if response.status_code == 200:
        response_200 = CampaignSegmentFields.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CampaignSegmentFields | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegmentFields | Error]:
    """The filter vocabulary, its value lists and the magic tags.

     Everything a segment builder needs to render itself: the filterable fields with their operators and
    a hint each, the live value lists for the `choice` fields, and the merge tags a template may use.

    The value lists are restricted to your own population — a reseller's country picker lists the
    countries their clients are actually in, not every country the platform sells into.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegmentFields | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegmentFields | Error | None:
    """The filter vocabulary, its value lists and the magic tags.

     Everything a segment builder needs to render itself: the filterable fields with their operators and
    a hint each, the live value lists for the `choice` fields, and the merge tags a template may use.

    The value lists are restricted to your own population — a reseller's country picker lists the
    countries their clients are actually in, not every country the platform sells into.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegmentFields | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSegmentFields | Error]:
    """The filter vocabulary, its value lists and the magic tags.

     Everything a segment builder needs to render itself: the filterable fields with their operators and
    a hint each, the live value lists for the `choice` fields, and the merge tags a template may use.

    The value lists are restricted to your own population — a reseller's country picker lists the
    countries their clients are actually in, not every country the platform sells into.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSegmentFields | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CampaignSegmentFields | Error | None:
    """The filter vocabulary, its value lists and the magic tags.

     Everything a segment builder needs to render itself: the filterable fields with their operators and
    a hint each, the live value lists for the `choice` fields, and the merge tags a template may use.

    The value lists are restricted to your own population — a reseller's country picker lists the
    countries their clients are actually in, not every country the platform sells into.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSegmentFields | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
