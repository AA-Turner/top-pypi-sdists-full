from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_us_registration_state import EmailMarketingUsRegistrationState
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
        "url": "/v1/email-marketing/sms/registrations/us",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingUsRegistrationState | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingUsRegistrationState.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingUsRegistrationState | Error]:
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
) -> Response[EmailMarketingUsRegistrationState | Error]:
    """This organisation's US 10DLC registration, and what one costs.

     Gated on `email_marketing.view`. Sending SMS to US numbers needs the sender's own brand and campaign
    registered with The Campaign Registry (10DLC). We register them through our provider on the
    customer's behalf. `quote` is the price charged when a registration is submitted (the provider's
    measured fees — brand, campaign review, the campaign's first `upfront_months` months and a US number
    for the same months — plus the margin row) and the monthly price after that. `registration` is the
    latest one (any status). `test_mode` true means a submission is made as a free test that never opens
    US.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingUsRegistrationState | Error]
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
) -> EmailMarketingUsRegistrationState | Error | None:
    """This organisation's US 10DLC registration, and what one costs.

     Gated on `email_marketing.view`. Sending SMS to US numbers needs the sender's own brand and campaign
    registered with The Campaign Registry (10DLC). We register them through our provider on the
    customer's behalf. `quote` is the price charged when a registration is submitted (the provider's
    measured fees — brand, campaign review, the campaign's first `upfront_months` months and a US number
    for the same months — plus the margin row) and the monthly price after that. `registration` is the
    latest one (any status). `test_mode` true means a submission is made as a free test that never opens
    US.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingUsRegistrationState | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingUsRegistrationState | Error]:
    """This organisation's US 10DLC registration, and what one costs.

     Gated on `email_marketing.view`. Sending SMS to US numbers needs the sender's own brand and campaign
    registered with The Campaign Registry (10DLC). We register them through our provider on the
    customer's behalf. `quote` is the price charged when a registration is submitted (the provider's
    measured fees — brand, campaign review, the campaign's first `upfront_months` months and a US number
    for the same months — plus the margin row) and the monthly price after that. `registration` is the
    latest one (any status). `test_mode` true means a submission is made as a free test that never opens
    US.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingUsRegistrationState | Error]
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
) -> EmailMarketingUsRegistrationState | Error | None:
    """This organisation's US 10DLC registration, and what one costs.

     Gated on `email_marketing.view`. Sending SMS to US numbers needs the sender's own brand and campaign
    registered with The Campaign Registry (10DLC). We register them through our provider on the
    customer's behalf. `quote` is the price charged when a registration is submitted (the provider's
    measured fees — brand, campaign review, the campaign's first `upfront_months` months and a US number
    for the same months — plus the margin row) and the monthly price after that. `registration` is the
    latest one (any status). `test_mode` true means a submission is made as a free test that never opens
    US.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingUsRegistrationState | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
