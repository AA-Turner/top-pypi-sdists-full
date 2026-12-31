from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_sheet import CampaignSheet
from ...models.error import Error
from ...models.inspect_campaign_sheet_body import InspectCampaignSheetBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: InspectCampaignSheetBody,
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
        "url": "/v1/email-marketing/site-sources/sheet",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CampaignSheet | Error | None:
    if response.status_code == 200:
        response_200 = CampaignSheet.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CampaignSheet | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InspectCampaignSheetBody,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSheet | Error]:
    """The columns and first answers of a Google sheet shared with us; nothing is saved.

     Gated on `email_marketing.manage`. The sheet's owner, or the person who shared it with `share_with`,
    must be the signed-in person by their verified email address; anybody else is refused without the
    sheet's name or contents. Without `mapping` the answer holds a first guess of the columns; the
    answers that mean consent are never guessed.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InspectCampaignSheetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSheet | Error]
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
    body: InspectCampaignSheetBody,
    org_id: UUID | Unset = UNSET,
) -> CampaignSheet | Error | None:
    """The columns and first answers of a Google sheet shared with us; nothing is saved.

     Gated on `email_marketing.manage`. The sheet's owner, or the person who shared it with `share_with`,
    must be the signed-in person by their verified email address; anybody else is refused without the
    sheet's name or contents. Without `mapping` the answer holds a first guess of the columns; the
    answers that mean consent are never guessed.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InspectCampaignSheetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSheet | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InspectCampaignSheetBody,
    org_id: UUID | Unset = UNSET,
) -> Response[CampaignSheet | Error]:
    """The columns and first answers of a Google sheet shared with us; nothing is saved.

     Gated on `email_marketing.manage`. The sheet's owner, or the person who shared it with `share_with`,
    must be the signed-in person by their verified email address; anybody else is refused without the
    sheet's name or contents. Without `mapping` the answer holds a first guess of the columns; the
    answers that mean consent are never guessed.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InspectCampaignSheetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CampaignSheet | Error]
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
    body: InspectCampaignSheetBody,
    org_id: UUID | Unset = UNSET,
) -> CampaignSheet | Error | None:
    """The columns and first answers of a Google sheet shared with us; nothing is saved.

     Gated on `email_marketing.manage`. The sheet's owner, or the person who shared it with `share_with`,
    must be the signed-in person by their verified email address; anybody else is refused without the
    sheet's name or contents. Without `mapping` the answer holds a first guess of the columns; the
    answers that mean consent are never guessed.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InspectCampaignSheetBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CampaignSheet | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
