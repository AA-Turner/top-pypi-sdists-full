from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_connector_lead_page import EmailMarketingConnectorLeadPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connector_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/connectors/{connector_id}/leads".format(
            connector_id=quote(str(connector_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingConnectorLeadPage | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingConnectorLeadPage.from_dict(response.json())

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
) -> Response[EmailMarketingConnectorLeadPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connector_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingConnectorLeadPage | Error]:
    """Leads from one connected website, newest first, each with its source.

    Args:
        connector_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingConnectorLeadPage | Error]
    """

    kwargs = _get_kwargs(
        connector_id=connector_id,
        org_id=org_id,
        after=after,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connector_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingConnectorLeadPage | Error | None:
    """Leads from one connected website, newest first, each with its source.

    Args:
        connector_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingConnectorLeadPage | Error
    """

    return sync_detailed(
        connector_id=connector_id,
        client=client,
        org_id=org_id,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    connector_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingConnectorLeadPage | Error]:
    """Leads from one connected website, newest first, each with its source.

    Args:
        connector_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingConnectorLeadPage | Error]
    """

    kwargs = _get_kwargs(
        connector_id=connector_id,
        org_id=org_id,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connector_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingConnectorLeadPage | Error | None:
    """Leads from one connected website, newest first, each with its source.

    Args:
        connector_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingConnectorLeadPage | Error
    """

    return (
        await asyncio_detailed(
            connector_id=connector_id,
            client=client,
            org_id=org_id,
            after=after,
            limit=limit,
        )
    ).parsed
