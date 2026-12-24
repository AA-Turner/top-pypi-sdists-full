from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_email_marketing_cold_sold_boxes_body import OrderEmailMarketingColdSoldBoxesBody
from ...models.order_email_marketing_cold_sold_boxes_response_201 import OrderEmailMarketingColdSoldBoxesResponse201
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    body: OrderEmailMarketingColdSoldBoxesBody,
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
        "url": "/v1/email-marketing/cold/mail-domains/{domain_id}/boxes".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderEmailMarketingColdSoldBoxesResponse201 | None:
    if response.status_code == 201:
        response_201 = OrderEmailMarketingColdSoldBoxesResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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
) -> Response[Error | OrderEmailMarketingColdSoldBoxesResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderEmailMarketingColdSoldBoxesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | OrderEmailMarketingColdSoldBoxesResponse201]:
    """Buy mailboxes on an active sending domain ($5 a box a month, Zinn® credit).

     Gated on `email_marketing.manage`. At most 3 boxes per domain, each an address on the domain. The
    first month for every box is debited from Zinn® credit as one entry before anything is made (refused
    with no money moved when the domain is not active, full, an address is wrong or taken, or the credit
    is short); the boxes are made at the vendor right after, in the background. Each box then renews
    monthly from Zinn® credit.

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderEmailMarketingColdSoldBoxesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderEmailMarketingColdSoldBoxesResponse201]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderEmailMarketingColdSoldBoxesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | OrderEmailMarketingColdSoldBoxesResponse201 | None:
    """Buy mailboxes on an active sending domain ($5 a box a month, Zinn® credit).

     Gated on `email_marketing.manage`. At most 3 boxes per domain, each an address on the domain. The
    first month for every box is debited from Zinn® credit as one entry before anything is made (refused
    with no money moved when the domain is not active, full, an address is wrong or taken, or the credit
    is short); the boxes are made at the vendor right after, in the background. Each box then renews
    monthly from Zinn® credit.

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderEmailMarketingColdSoldBoxesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderEmailMarketingColdSoldBoxesResponse201
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderEmailMarketingColdSoldBoxesBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | OrderEmailMarketingColdSoldBoxesResponse201]:
    """Buy mailboxes on an active sending domain ($5 a box a month, Zinn® credit).

     Gated on `email_marketing.manage`. At most 3 boxes per domain, each an address on the domain. The
    first month for every box is debited from Zinn® credit as one entry before anything is made (refused
    with no money moved when the domain is not active, full, an address is wrong or taken, or the credit
    is short); the boxes are made at the vendor right after, in the background. Each box then renews
    monthly from Zinn® credit.

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderEmailMarketingColdSoldBoxesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderEmailMarketingColdSoldBoxesResponse201]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderEmailMarketingColdSoldBoxesBody,
    org_id: UUID | Unset = UNSET,
) -> Error | OrderEmailMarketingColdSoldBoxesResponse201 | None:
    """Buy mailboxes on an active sending domain ($5 a box a month, Zinn® credit).

     Gated on `email_marketing.manage`. At most 3 boxes per domain, each an address on the domain. The
    first month for every box is debited from Zinn® credit as one entry before anything is made (refused
    with no money moved when the domain is not active, full, an address is wrong or taken, or the credit
    is short); the boxes are made at the vendor right after, in the background. Each box then renews
    monthly from Zinn® credit.

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OrderEmailMarketingColdSoldBoxesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderEmailMarketingColdSoldBoxesResponse201
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
