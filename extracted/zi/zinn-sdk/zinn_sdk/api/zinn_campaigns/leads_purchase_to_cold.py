from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_import import EmailMarketingColdImport
from ...models.error import Error
from ...models.leads_purchase_to_cold_body import LeadsPurchaseToColdBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    purchase_id: UUID,
    *,
    body: LeadsPurchaseToColdBody,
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
        "url": "/v1/leads/purchases/{purchase_id}/to-cold-outreach".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdImport | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingColdImport.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdImport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPurchaseToColdBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdImport | Error]:
    """Send a purchase's leads to Cold Outreach as an import (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true`, exactly as for `POST /v1/email-
    marketing/cold/imports`; each row carries its lead source in `attributes`. Answers `202` with the
    import.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsPurchaseToColdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdImport | Error]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPurchaseToColdBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdImport | Error | None:
    """Send a purchase's leads to Cold Outreach as an import (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true`, exactly as for `POST /v1/email-
    marketing/cold/imports`; each row carries its lead source in `attributes`. Answers `202` with the
    import.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsPurchaseToColdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdImport | Error
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPurchaseToColdBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdImport | Error]:
    """Send a purchase's leads to Cold Outreach as an import (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true`, exactly as for `POST /v1/email-
    marketing/cold/imports`; each row carries its lead source in `attributes`. Answers `202` with the
    import.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsPurchaseToColdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdImport | Error]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPurchaseToColdBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdImport | Error | None:
    """Send a purchase's leads to Cold Outreach as an import (checked in the background).

     Gated on `email_marketing.manage`. `attested` must be `true`, exactly as for `POST /v1/email-
    marketing/cold/imports`; each row carries its lead source in `attributes`. Answers `202` with the
    import.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsPurchaseToColdBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdImport | Error
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
