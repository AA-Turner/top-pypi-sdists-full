from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_email_marketing_cold_sold_boxes_response_200 import ListEmailMarketingColdSoldBoxesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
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
        "url": "/v1/email-marketing/cold/mail-domains/{domain_id}/boxes".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListEmailMarketingColdSoldBoxesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListEmailMarketingColdSoldBoxesResponse200.from_dict(response.json())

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
) -> Response[Error | ListEmailMarketingColdSoldBoxesResponse200]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListEmailMarketingColdSoldBoxesResponse200]:
    """The mailboxes sold on one sending domain.

     Gated on `email_marketing.view`. Every box we sold on the domain, any state (`paid` -> `live`;
    `paused` while a month is unpaid, deleted on day 30; `held` while the domain is not active;
    `refunded` when it could not be made).

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListEmailMarketingColdSoldBoxesResponse200]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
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
    org_id: UUID | Unset = UNSET,
) -> Error | ListEmailMarketingColdSoldBoxesResponse200 | None:
    """The mailboxes sold on one sending domain.

     Gated on `email_marketing.view`. Every box we sold on the domain, any state (`paid` -> `live`;
    `paused` while a month is unpaid, deleted on day 30; `held` while the domain is not active;
    `refunded` when it could not be made).

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListEmailMarketingColdSoldBoxesResponse200
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListEmailMarketingColdSoldBoxesResponse200]:
    """The mailboxes sold on one sending domain.

     Gated on `email_marketing.view`. Every box we sold on the domain, any state (`paid` -> `live`;
    `paused` while a month is unpaid, deleted on day 30; `held` while the domain is not active;
    `refunded` when it could not be made).

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListEmailMarketingColdSoldBoxesResponse200]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListEmailMarketingColdSoldBoxesResponse200 | None:
    """The mailboxes sold on one sending domain.

     Gated on `email_marketing.view`. Every box we sold on the domain, any state (`paid` -> `live`;
    `paused` while a month is unpaid, deleted on day 30; `held` while the domain is not active;
    `refunded` when it could not be made).

    Args:
        domain_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListEmailMarketingColdSoldBoxesResponse200
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
