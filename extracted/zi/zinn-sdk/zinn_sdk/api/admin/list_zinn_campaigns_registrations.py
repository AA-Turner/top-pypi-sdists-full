from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_zinn_campaigns_registrations_response_200 import ListZinnCampaignsRegistrationsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    after: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/zinn-campaigns/registrations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListZinnCampaignsRegistrationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListZinnCampaignsRegistrationsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListZinnCampaignsRegistrationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Response[Error | ListZinnCampaignsRegistrationsResponse200]:
    """Customers' US 10DLC sender registrations, newest first (staff).

     Every organisation's US 10DLC registration (brand + campaign registered through the provider on the
    customer's behalf): our status, the provider's brand / identity / campaign states, the reason when
    rejected or lapsed, the number once assigned, what the customer paid, our measured cost and any
    refund. Keyset pages of 100 (`after`). A lapsed registration means the monthly fee could not be
    charged: US sending is closed for that organisation and the campaign should be deactivated at the
    provider. Requires `abuse.view` or `billing.entitlement.manage`.

    Args:
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListZinnCampaignsRegistrationsResponse200]
    """

    kwargs = _get_kwargs(
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Error | ListZinnCampaignsRegistrationsResponse200 | None:
    """Customers' US 10DLC sender registrations, newest first (staff).

     Every organisation's US 10DLC registration (brand + campaign registered through the provider on the
    customer's behalf): our status, the provider's brand / identity / campaign states, the reason when
    rejected or lapsed, the number once assigned, what the customer paid, our measured cost and any
    refund. Keyset pages of 100 (`after`). A lapsed registration means the monthly fee could not be
    charged: US sending is closed for that organisation and the campaign should be deactivated at the
    provider. Requires `abuse.view` or `billing.entitlement.manage`.

    Args:
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListZinnCampaignsRegistrationsResponse200
    """

    return sync_detailed(
        client=client,
        after=after,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Response[Error | ListZinnCampaignsRegistrationsResponse200]:
    """Customers' US 10DLC sender registrations, newest first (staff).

     Every organisation's US 10DLC registration (brand + campaign registered through the provider on the
    customer's behalf): our status, the provider's brand / identity / campaign states, the reason when
    rejected or lapsed, the number once assigned, what the customer paid, our measured cost and any
    refund. Keyset pages of 100 (`after`). A lapsed registration means the monthly fee could not be
    charged: US sending is closed for that organisation and the campaign should be deactivated at the
    provider. Requires `abuse.view` or `billing.entitlement.manage`.

    Args:
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListZinnCampaignsRegistrationsResponse200]
    """

    kwargs = _get_kwargs(
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    after: UUID | Unset = UNSET,
) -> Error | ListZinnCampaignsRegistrationsResponse200 | None:
    """Customers' US 10DLC sender registrations, newest first (staff).

     Every organisation's US 10DLC registration (brand + campaign registered through the provider on the
    customer's behalf): our status, the provider's brand / identity / campaign states, the reason when
    rejected or lapsed, the number once assigned, what the customer paid, our measured cost and any
    refund. Keyset pages of 100 (`after`). A lapsed registration means the monthly fee could not be
    charged: US sending is closed for that organisation and the campaign should be deactivated at the
    provider. Requires `abuse.view` or `billing.entitlement.manage`.

    Args:
        after (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListZinnCampaignsRegistrationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            after=after,
        )
    ).parsed
