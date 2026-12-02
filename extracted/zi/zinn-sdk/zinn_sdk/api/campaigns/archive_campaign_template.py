from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.archive_campaign_template_response_200 import ArchiveCampaignTemplateResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    template_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/campaigns/templates/{template_id}".format(
            template_id=quote(str(template_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ArchiveCampaignTemplateResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ArchiveCampaignTemplateResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ArchiveCampaignTemplateResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    template_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ArchiveCampaignTemplateResponse200 | Error]:
    """Archive a template and retire its translation sources.

     Archived rather than deleted, and its translation sources are retired in the same call — a dead
    source is not inert, it is `missing`, so the pipeline would go on paying to translate it into 57
    languages for a template nobody will send.

    Args:
        template_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchiveCampaignTemplateResponse200 | Error]
    """

    kwargs = _get_kwargs(
        template_id=template_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    template_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ArchiveCampaignTemplateResponse200 | Error | None:
    """Archive a template and retire its translation sources.

     Archived rather than deleted, and its translation sources are retired in the same call — a dead
    source is not inert, it is `missing`, so the pipeline would go on paying to translate it into 57
    languages for a template nobody will send.

    Args:
        template_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchiveCampaignTemplateResponse200 | Error
    """

    return sync_detailed(
        template_id=template_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    template_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ArchiveCampaignTemplateResponse200 | Error]:
    """Archive a template and retire its translation sources.

     Archived rather than deleted, and its translation sources are retired in the same call — a dead
    source is not inert, it is `missing`, so the pipeline would go on paying to translate it into 57
    languages for a template nobody will send.

    Args:
        template_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ArchiveCampaignTemplateResponse200 | Error]
    """

    kwargs = _get_kwargs(
        template_id=template_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    template_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ArchiveCampaignTemplateResponse200 | Error | None:
    """Archive a template and retire its translation sources.

     Archived rather than deleted, and its translation sources are retired in the same call — a dead
    source is not inert, it is `missing`, so the pipeline would go on paying to translate it into 57
    languages for a template nobody will send.

    Args:
        template_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ArchiveCampaignTemplateResponse200 | Error
    """

    return (
        await asyncio_detailed(
            template_id=template_id,
            client=client,
        )
    ).parsed
