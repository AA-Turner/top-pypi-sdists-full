from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_deliverability_settings import EmailMarketingDeliverabilitySettings
from ...models.email_marketing_deliverability_write import EmailMarketingDeliverabilityWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingDeliverabilityWrite,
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
        "method": "put",
        "url": "/v1/email-marketing/deliverability-settings",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingDeliverabilitySettings | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingDeliverabilitySettings.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    """Set or clear this organisation's threshold overrides.

     Gated on `email_marketing.manage`. Only the fields sent change; `null` returns a field to the
    platform default. A rate is basis points 1..10000; anything else is refused with `400`
    (`refusal.campaigns.thresholdInvalid`). While staff have locked the thresholds the change is refused
    with `409` (`refusal.campaigns.thresholdsLocked`). Audited as `email_marketing.thresholds.update`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingDeliverabilityWrite): Only the fields sent change; `null` clears an
            override (back to the platform default).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDeliverabilitySettings | Error]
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
    body: EmailMarketingDeliverabilityWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingDeliverabilitySettings | Error | None:
    """Set or clear this organisation's threshold overrides.

     Gated on `email_marketing.manage`. Only the fields sent change; `null` returns a field to the
    platform default. A rate is basis points 1..10000; anything else is refused with `400`
    (`refusal.campaigns.thresholdInvalid`). While staff have locked the thresholds the change is refused
    with `409` (`refusal.campaigns.thresholdsLocked`). Audited as `email_marketing.thresholds.update`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingDeliverabilityWrite): Only the fields sent change; `null` clears an
            override (back to the platform default).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDeliverabilitySettings | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingDeliverabilityWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingDeliverabilitySettings | Error]:
    """Set or clear this organisation's threshold overrides.

     Gated on `email_marketing.manage`. Only the fields sent change; `null` returns a field to the
    platform default. A rate is basis points 1..10000; anything else is refused with `400`
    (`refusal.campaigns.thresholdInvalid`). While staff have locked the thresholds the change is refused
    with `409` (`refusal.campaigns.thresholdsLocked`). Audited as `email_marketing.thresholds.update`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingDeliverabilityWrite): Only the fields sent change; `null` clears an
            override (back to the platform default).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingDeliverabilitySettings | Error]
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
    body: EmailMarketingDeliverabilityWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingDeliverabilitySettings | Error | None:
    """Set or clear this organisation's threshold overrides.

     Gated on `email_marketing.manage`. Only the fields sent change; `null` returns a field to the
    platform default. A rate is basis points 1..10000; anything else is refused with `400`
    (`refusal.campaigns.thresholdInvalid`). While staff have locked the thresholds the change is refused
    with `409` (`refusal.campaigns.thresholdsLocked`). Audited as `email_marketing.thresholds.update`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingDeliverabilityWrite): Only the fields sent change; `null` clears an
            override (back to the platform default).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingDeliverabilitySettings | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
