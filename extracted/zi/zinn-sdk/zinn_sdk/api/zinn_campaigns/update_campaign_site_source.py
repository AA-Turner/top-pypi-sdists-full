from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_site_source import CampaignSiteSource
from ...models.error import Error
from ...models.update_campaign_site_source_body import UpdateCampaignSiteSourceBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    source_id: UUID,
    *,
    body: UpdateCampaignSiteSourceBody,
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
        "method": "patch",
        "url": "/v1/email-marketing/site-sources/{source_id}".format(
            source_id=quote(str(source_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CampaignSiteSource | Error | None:
    if response.status_code == 200:
        response_200 = CampaignSiteSource.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CampaignSiteSource | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCampaignSiteSourceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSiteSource | Error]:
    """Pause, resume, re-map or re-list one site source.

     Gated on `email_marketing.manage`; audit-logged (`email_marketing.site_source.update`). A new
    mapping reads the table again from the start; resuming makes it due at the next sweep.

    Args:
        source_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateCampaignSiteSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSiteSource | Error]
    """

    kwargs = _get_kwargs(
        source_id=source_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCampaignSiteSourceBody,
    org_id: UUID | Unset = UNSET,
) -> CampaignSiteSource | Error | None:
    """Pause, resume, re-map or re-list one site source.

     Gated on `email_marketing.manage`; audit-logged (`email_marketing.site_source.update`). A new
    mapping reads the table again from the start; resuming makes it due at the next sweep.

    Args:
        source_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateCampaignSiteSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSiteSource | Error
    """

    return sync_detailed(
        source_id=source_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCampaignSiteSourceBody,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSiteSource | Error]:
    """Pause, resume, re-map or re-list one site source.

     Gated on `email_marketing.manage`; audit-logged (`email_marketing.site_source.update`). A new
    mapping reads the table again from the start; resuming makes it due at the next sweep.

    Args:
        source_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateCampaignSiteSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSiteSource | Error]
    """

    kwargs = _get_kwargs(
        source_id=source_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateCampaignSiteSourceBody,
    org_id: UUID | Unset = UNSET,
) -> CampaignSiteSource | Error | None:
    """Pause, resume, re-map or re-list one site source.

     Gated on `email_marketing.manage`; audit-logged (`email_marketing.site_source.update`). A new
    mapping reads the table again from the start; resuming makes it due at the next sweep.

    Args:
        source_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateCampaignSiteSourceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSiteSource | Error
    """

    return (
        await asyncio_detailed(
            source_id=source_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
