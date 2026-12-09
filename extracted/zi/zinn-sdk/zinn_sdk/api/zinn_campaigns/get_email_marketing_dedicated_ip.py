from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_dedicated_ip_list import EmailMarketingDedicatedIpList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "url": "/v1/email-marketing/dedicated-ip",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingDedicatedIpList | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingDedicatedIpList.from_dict(response.json())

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
) -> Response[EmailMarketingDedicatedIpList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingDedicatedIpList | Error]:
    """The dedicated sending IP this organisation pays for, and where it is.

     Gated on `email_marketing.view`. One item per dedicated IP the `campaigns_dedicated_ip` add-on pays
    for; empty when there is none. `state` is `reserved` (paid, not yet in the pool: `waiting_for` says
    `domain` or `provisioning`), `warming` (the 28-send-day ramp, with `warmup_day`), `active` (the IP
    carries all managed mail) or `held` (the add-on is unpaid: kept for 30 days, `release_at` is when it
    goes back to our pool; `waiting_for` is `payment`). Our spare pool and released rows are never
    shown; vendor ids are never returned.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDedicatedIpList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingDedicatedIpList | Error | None:
    """The dedicated sending IP this organisation pays for, and where it is.

     Gated on `email_marketing.view`. One item per dedicated IP the `campaigns_dedicated_ip` add-on pays
    for; empty when there is none. `state` is `reserved` (paid, not yet in the pool: `waiting_for` says
    `domain` or `provisioning`), `warming` (the 28-send-day ramp, with `warmup_day`), `active` (the IP
    carries all managed mail) or `held` (the add-on is unpaid: kept for 30 days, `release_at` is when it
    goes back to our pool; `waiting_for` is `payment`). Our spare pool and released rows are never
    shown; vendor ids are never returned.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDedicatedIpList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingDedicatedIpList | Error]:
    """The dedicated sending IP this organisation pays for, and where it is.

     Gated on `email_marketing.view`. One item per dedicated IP the `campaigns_dedicated_ip` add-on pays
    for; empty when there is none. `state` is `reserved` (paid, not yet in the pool: `waiting_for` says
    `domain` or `provisioning`), `warming` (the 28-send-day ramp, with `warmup_day`), `active` (the IP
    carries all managed mail) or `held` (the add-on is unpaid: kept for 30 days, `release_at` is when it
    goes back to our pool; `waiting_for` is `payment`). Our spare pool and released rows are never
    shown; vendor ids are never returned.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDedicatedIpList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingDedicatedIpList | Error | None:
    """The dedicated sending IP this organisation pays for, and where it is.

     Gated on `email_marketing.view`. One item per dedicated IP the `campaigns_dedicated_ip` add-on pays
    for; empty when there is none. `state` is `reserved` (paid, not yet in the pool: `waiting_for` says
    `domain` or `provisioning`), `warming` (the 28-send-day ramp, with `warmup_day`), `active` (the IP
    carries all managed mail) or `held` (the add-on is unpaid: kept for 30 days, `release_at` is when it
    goes back to our pool; `waiting_for` is `payment`). Our spare pool and released rows are never
    shown; vendor ids are never returned.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDedicatedIpList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
