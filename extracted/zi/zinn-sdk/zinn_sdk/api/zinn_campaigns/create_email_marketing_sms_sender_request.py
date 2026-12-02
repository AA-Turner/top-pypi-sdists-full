from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_email_marketing_sms_sender_request_body import CreateEmailMarketingSmsSenderRequestBody
from ...models.email_marketing_sender_request import EmailMarketingSenderRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateEmailMarketingSmsSenderRequestBody,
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
        "url": "/v1/email-marketing/sms/sender-requests",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingSenderRequest | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingSenderRequest.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingSenderRequest | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateEmailMarketingSmsSenderRequestBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSenderRequest | Error]:
    """Ask to register this organisation's own SMS sender name in another country.

     Gated on `email_marketing.manage`. Countries in `sender_request_countries` (on `GET /v1/email-
    marketing/sms`) only deliver texts from a sender registered there first. This records the request
    with our team, who file it with the carrier; approvals can take a few days. When approved, that
    country opens for this organisation alone and its texts go out under this name, never Zinn®'s. Free:
    nothing is charged. One open request per country. Refusal: `CAMPAIGNS_SENDER_REQUEST_REFUSED` (400,
    or 409 when the country is already open or already has a request waiting; `details[].code` says
    why). Audited (`email_marketing.sms.sender_request.create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingSmsSenderRequestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSenderRequest | Error]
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
    body: CreateEmailMarketingSmsSenderRequestBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSenderRequest | Error | None:
    """Ask to register this organisation's own SMS sender name in another country.

     Gated on `email_marketing.manage`. Countries in `sender_request_countries` (on `GET /v1/email-
    marketing/sms`) only deliver texts from a sender registered there first. This records the request
    with our team, who file it with the carrier; approvals can take a few days. When approved, that
    country opens for this organisation alone and its texts go out under this name, never Zinn®'s. Free:
    nothing is charged. One open request per country. Refusal: `CAMPAIGNS_SENDER_REQUEST_REFUSED` (400,
    or 409 when the country is already open or already has a request waiting; `details[].code` says
    why). Audited (`email_marketing.sms.sender_request.create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingSmsSenderRequestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSenderRequest | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateEmailMarketingSmsSenderRequestBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSenderRequest | Error]:
    """Ask to register this organisation's own SMS sender name in another country.

     Gated on `email_marketing.manage`. Countries in `sender_request_countries` (on `GET /v1/email-
    marketing/sms`) only deliver texts from a sender registered there first. This records the request
    with our team, who file it with the carrier; approvals can take a few days. When approved, that
    country opens for this organisation alone and its texts go out under this name, never Zinn®'s. Free:
    nothing is charged. One open request per country. Refusal: `CAMPAIGNS_SENDER_REQUEST_REFUSED` (400,
    or 409 when the country is already open or already has a request waiting; `details[].code` says
    why). Audited (`email_marketing.sms.sender_request.create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingSmsSenderRequestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSenderRequest | Error]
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
    body: CreateEmailMarketingSmsSenderRequestBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSenderRequest | Error | None:
    """Ask to register this organisation's own SMS sender name in another country.

     Gated on `email_marketing.manage`. Countries in `sender_request_countries` (on `GET /v1/email-
    marketing/sms`) only deliver texts from a sender registered there first. This records the request
    with our team, who file it with the carrier; approvals can take a few days. When approved, that
    country opens for this organisation alone and its texts go out under this name, never Zinn®'s. Free:
    nothing is charged. One open request per country. Refusal: `CAMPAIGNS_SENDER_REQUEST_REFUSED` (400,
    or 409 when the country is already open or already has a request waiting; `details[].code` says
    why). Audited (`email_marketing.sms.sender_request.create`).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateEmailMarketingSmsSenderRequestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSenderRequest | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
