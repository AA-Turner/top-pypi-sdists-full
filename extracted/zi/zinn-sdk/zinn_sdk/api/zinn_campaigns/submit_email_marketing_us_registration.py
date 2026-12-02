from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_us_registration import EmailMarketingUsRegistration
from ...models.error import Error
from ...models.submit_email_marketing_us_registration_body import SubmitEmailMarketingUsRegistrationBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SubmitEmailMarketingUsRegistrationBody,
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
        "url": "/v1/email-marketing/sms/registrations/us",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingUsRegistration | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingUsRegistration.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingUsRegistration | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SubmitEmailMarketingUsRegistrationBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingUsRegistration | Error]:
    """Submit this organisation's brand and campaign for US 10DLC (charged on submit).

     Gated on `email_marketing.manage`, and only while SMS is open to the organisation. The quote's
    upfront price is taken from the Zinn® credit balance now (nothing in test mode); the brand and
    campaign go to the provider in the background (`202`), and the carriers' review takes days. If the
    provider refuses the details, or the carriers reject the campaign, the part of the price the
    provider did not bill is returned. Once approved, a US number is assigned and US opens for this
    organisation only; the monthly price is then taken each month (an unpaid month closes US again).
    Refusals: `CAMPAIGNS_ALREADY_REGISTERED` (409), `CAMPAIGNS_NO_CREDIT` (402), `CAMPAIGNS_NOT_OPEN` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), `CAMPAIGNS_UNPRICED` (503). Audited
    (`email_marketing.registration.submit`). A live registration whose request was lost before its price
    was taken (left submitting for 15 minutes) is settled by the ledger on the next submit: removed if
    nothing was charged, sent on if it was; audited (`email_marketing.registration.recover`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitEmailMarketingUsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingUsRegistration | Error]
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
    body: SubmitEmailMarketingUsRegistrationBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingUsRegistration | Error | None:
    """Submit this organisation's brand and campaign for US 10DLC (charged on submit).

     Gated on `email_marketing.manage`, and only while SMS is open to the organisation. The quote's
    upfront price is taken from the Zinn® credit balance now (nothing in test mode); the brand and
    campaign go to the provider in the background (`202`), and the carriers' review takes days. If the
    provider refuses the details, or the carriers reject the campaign, the part of the price the
    provider did not bill is returned. Once approved, a US number is assigned and US opens for this
    organisation only; the monthly price is then taken each month (an unpaid month closes US again).
    Refusals: `CAMPAIGNS_ALREADY_REGISTERED` (409), `CAMPAIGNS_NO_CREDIT` (402), `CAMPAIGNS_NOT_OPEN` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), `CAMPAIGNS_UNPRICED` (503). Audited
    (`email_marketing.registration.submit`). A live registration whose request was lost before its price
    was taken (left submitting for 15 minutes) is settled by the ledger on the next submit: removed if
    nothing was charged, sent on if it was; audited (`email_marketing.registration.recover`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitEmailMarketingUsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingUsRegistration | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SubmitEmailMarketingUsRegistrationBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingUsRegistration | Error]:
    """Submit this organisation's brand and campaign for US 10DLC (charged on submit).

     Gated on `email_marketing.manage`, and only while SMS is open to the organisation. The quote's
    upfront price is taken from the Zinn® credit balance now (nothing in test mode); the brand and
    campaign go to the provider in the background (`202`), and the carriers' review takes days. If the
    provider refuses the details, or the carriers reject the campaign, the part of the price the
    provider did not bill is returned. Once approved, a US number is assigned and US opens for this
    organisation only; the monthly price is then taken each month (an unpaid month closes US again).
    Refusals: `CAMPAIGNS_ALREADY_REGISTERED` (409), `CAMPAIGNS_NO_CREDIT` (402), `CAMPAIGNS_NOT_OPEN` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), `CAMPAIGNS_UNPRICED` (503). Audited
    (`email_marketing.registration.submit`). A live registration whose request was lost before its price
    was taken (left submitting for 15 minutes) is settled by the ledger on the next submit: removed if
    nothing was charged, sent on if it was; audited (`email_marketing.registration.recover`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitEmailMarketingUsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingUsRegistration | Error]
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
    body: SubmitEmailMarketingUsRegistrationBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingUsRegistration | Error | None:
    """Submit this organisation's brand and campaign for US 10DLC (charged on submit).

     Gated on `email_marketing.manage`, and only while SMS is open to the organisation. The quote's
    upfront price is taken from the Zinn® credit balance now (nothing in test mode); the brand and
    campaign go to the provider in the background (`202`), and the carriers' review takes days. If the
    provider refuses the details, or the carriers reject the campaign, the part of the price the
    provider did not bill is returned. Once approved, a US number is assigned and US opens for this
    organisation only; the monthly price is then taken each month (an unpaid month closes US again).
    Refusals: `CAMPAIGNS_ALREADY_REGISTERED` (409), `CAMPAIGNS_NO_CREDIT` (402), `CAMPAIGNS_NOT_OPEN` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), `CAMPAIGNS_UNPRICED` (503). Audited
    (`email_marketing.registration.submit`). A live registration whose request was lost before its price
    was taken (left submitting for 15 minutes) is settled by the ledger on the next submit: removed if
    nothing was charged, sent on if it was; audited (`email_marketing.registration.recover`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitEmailMarketingUsRegistrationBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingUsRegistration | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
