from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.leads_dispute_create_body import LeadsDisputeCreateBody
from ...models.leads_dispute_create_response_200 import LeadsDisputeCreateResponse200
from ...models.leads_dispute_create_response_201 import LeadsDisputeCreateResponse201
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LeadsDisputeCreateBody,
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
        "url": "/v1/leads/disputes",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201 | None:
    if response.status_code == 200:
        response_200 = LeadsDisputeCreateResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = LeadsDisputeCreateResponse201.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsDisputeCreateBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201]:
    """Report one bought lead that hard-bounced or is wrong; it is credited back as Zinn® credit.

     Gated on `email_marketing.manage`. Within 30 days of delivery, else `409`
    `refusal.leads.disputeWindow`. `bounced` with our own Cold Outreach bounce on record is credited at
    once (the price paid for that lead, in the wallet currency, as Zinn® credit, never cash); a bounce
    we see later credits the open report. `wrong` waits for staff. One report per lead: a repeat returns
    the first with `200`. An unknown lead answers `404` `refusal.leads.itemNotFound`; a missing reason
    `400` `refusal.leads.disputeReason`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsDisputeCreateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201]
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
    body: LeadsDisputeCreateBody,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201 | None:
    """Report one bought lead that hard-bounced or is wrong; it is credited back as Zinn® credit.

     Gated on `email_marketing.manage`. Within 30 days of delivery, else `409`
    `refusal.leads.disputeWindow`. `bounced` with our own Cold Outreach bounce on record is credited at
    once (the price paid for that lead, in the wallet currency, as Zinn® credit, never cash); a bounce
    we see later credits the open report. `wrong` waits for staff. One report per lead: a repeat returns
    the first with `200`. An unknown lead answers `404` `refusal.leads.itemNotFound`; a missing reason
    `400` `refusal.leads.disputeReason`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsDisputeCreateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsDisputeCreateBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201]:
    """Report one bought lead that hard-bounced or is wrong; it is credited back as Zinn® credit.

     Gated on `email_marketing.manage`. Within 30 days of delivery, else `409`
    `refusal.leads.disputeWindow`. `bounced` with our own Cold Outreach bounce on record is credited at
    once (the price paid for that lead, in the wallet currency, as Zinn® credit, never cash); a bounce
    we see later credits the open report. `wrong` waits for staff. One report per lead: a repeat returns
    the first with `200`. An unknown lead answers `404` `refusal.leads.itemNotFound`; a missing reason
    `400` `refusal.leads.disputeReason`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsDisputeCreateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201]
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
    body: LeadsDisputeCreateBody,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201 | None:
    """Report one bought lead that hard-bounced or is wrong; it is credited back as Zinn® credit.

     Gated on `email_marketing.manage`. Within 30 days of delivery, else `409`
    `refusal.leads.disputeWindow`. `bounced` with our own Cold Outreach bounce on record is credited at
    once (the price paid for that lead, in the wallet currency, as Zinn® credit, never cash); a bounce
    we see later credits the open report. `wrong` waits for staff. One report per lead: a repeat returns
    the first with `200`. An unknown lead answers `404` `refusal.leads.itemNotFound`; a missing reason
    `400` `refusal.leads.disputeReason`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsDisputeCreateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsDisputeCreateResponse200 | LeadsDisputeCreateResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
