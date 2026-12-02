from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_campaign_plan import ContentCampaignPlan
from ...models.content_campaign_write import ContentCampaignWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ContentCampaignWrite,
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
        "url": "/v1/content/campaigns",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContentCampaignPlan | Error | None:
    if response.status_code == 201:
        response_201 = ContentCampaignPlan.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContentCampaignPlan | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[ContentCampaignPlan | Error]:
    """Schedule a run of articles across a window.

     Creates one queued article per topic, each targeting every site the campaign resolved to, each with
    its own moment inside the drip window. Gated on `links.edit`.

    **Nothing is started by this call.** The articles are queued as `pending` runs and a Temporal sweep
    starts each when its moment arrives — so the request path carries no long work, generation cost is
    spread across the window rather than paid upfront, and a campaign created during a Temporal outage
    is visible and simply starts late.

    Refused with 422 when the account is not in good standing: we do not spend money on an account that
    is not being paid for.

    Args:
        org_id (UUID | Unset):
        body (ContentCampaignWrite): Exactly one of `site_ids` or `site_group_id` must be given.
            Both, or neither, is refused with one sentence — from the customer's chair they are the
            same mistake: they have not said where to post.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaignPlan | Error]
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
    body: ContentCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> ContentCampaignPlan | Error | None:
    """Schedule a run of articles across a window.

     Creates one queued article per topic, each targeting every site the campaign resolved to, each with
    its own moment inside the drip window. Gated on `links.edit`.

    **Nothing is started by this call.** The articles are queued as `pending` runs and a Temporal sweep
    starts each when its moment arrives — so the request path carries no long work, generation cost is
    spread across the window rather than paid upfront, and a campaign created during a Temporal outage
    is visible and simply starts late.

    Refused with 422 when the account is not in good standing: we do not spend money on an account that
    is not being paid for.

    Args:
        org_id (UUID | Unset):
        body (ContentCampaignWrite): Exactly one of `site_ids` or `site_group_id` must be given.
            Both, or neither, is refused with one sentence — from the customer's chair they are the
            same mistake: they have not said where to post.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaignPlan | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ContentCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[ContentCampaignPlan | Error]:
    """Schedule a run of articles across a window.

     Creates one queued article per topic, each targeting every site the campaign resolved to, each with
    its own moment inside the drip window. Gated on `links.edit`.

    **Nothing is started by this call.** The articles are queued as `pending` runs and a Temporal sweep
    starts each when its moment arrives — so the request path carries no long work, generation cost is
    spread across the window rather than paid upfront, and a campaign created during a Temporal outage
    is visible and simply starts late.

    Refused with 422 when the account is not in good standing: we do not spend money on an account that
    is not being paid for.

    Args:
        org_id (UUID | Unset):
        body (ContentCampaignWrite): Exactly one of `site_ids` or `site_group_id` must be given.
            Both, or neither, is refused with one sentence — from the customer's chair they are the
            same mistake: they have not said where to post.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentCampaignPlan | Error]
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
    body: ContentCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> ContentCampaignPlan | Error | None:
    """Schedule a run of articles across a window.

     Creates one queued article per topic, each targeting every site the campaign resolved to, each with
    its own moment inside the drip window. Gated on `links.edit`.

    **Nothing is started by this call.** The articles are queued as `pending` runs and a Temporal sweep
    starts each when its moment arrives — so the request path carries no long work, generation cost is
    spread across the window rather than paid upfront, and a campaign created during a Temporal outage
    is visible and simply starts late.

    Refused with 422 when the account is not in good standing: we do not spend money on an account that
    is not being paid for.

    Args:
        org_id (UUID | Unset):
        body (ContentCampaignWrite): Exactly one of `site_ids` or `site_group_id` must be given.
            Both, or neither, is refused with one sentence — from the customer's chair they are the
            same mistake: they have not said where to post.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentCampaignPlan | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
