from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_zero_bounce import EmailMarketingZeroBounce
from ...models.email_marketing_zero_bounce_connect import EmailMarketingZeroBounceConnect
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingZeroBounceConnect,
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
        "url": "/v1/email-marketing/zerobounce",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingZeroBounce | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingZeroBounce.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingZeroBounce | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingZeroBounceConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingZeroBounce | Error]:
    """Connect (or replace) this organisation's own ZeroBounce API key.

     Gated on `email_marketing.manage`. The key is checked first with ZeroBounce's free credit-balance
    call, then stored in Vault; nothing is stored when the check fails. A key ZeroBounce does not accept
    is refused with `400` (`refusal.campaigns.zerobounceKeyInvalid`); ZeroBounce not answering is `503`
    (`refusal.campaigns.zerobounceUnavailable`), and our secret store not answering is `503`
    (`refusal.campaigns.vaultUnavailable`). Campaigns that were paused waiting for a key
    (`zerobounce_key`) carry on by themselves. Audited as `email_marketing.zerobounce.connect` with the
    credit balance (never the key).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingZeroBounceConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingZeroBounce | Error]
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
    body: EmailMarketingZeroBounceConnect,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingZeroBounce | Error | None:
    """Connect (or replace) this organisation's own ZeroBounce API key.

     Gated on `email_marketing.manage`. The key is checked first with ZeroBounce's free credit-balance
    call, then stored in Vault; nothing is stored when the check fails. A key ZeroBounce does not accept
    is refused with `400` (`refusal.campaigns.zerobounceKeyInvalid`); ZeroBounce not answering is `503`
    (`refusal.campaigns.zerobounceUnavailable`), and our secret store not answering is `503`
    (`refusal.campaigns.vaultUnavailable`). Campaigns that were paused waiting for a key
    (`zerobounce_key`) carry on by themselves. Audited as `email_marketing.zerobounce.connect` with the
    credit balance (never the key).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingZeroBounceConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingZeroBounce | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingZeroBounceConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingZeroBounce | Error]:
    """Connect (or replace) this organisation's own ZeroBounce API key.

     Gated on `email_marketing.manage`. The key is checked first with ZeroBounce's free credit-balance
    call, then stored in Vault; nothing is stored when the check fails. A key ZeroBounce does not accept
    is refused with `400` (`refusal.campaigns.zerobounceKeyInvalid`); ZeroBounce not answering is `503`
    (`refusal.campaigns.zerobounceUnavailable`), and our secret store not answering is `503`
    (`refusal.campaigns.vaultUnavailable`). Campaigns that were paused waiting for a key
    (`zerobounce_key`) carry on by themselves. Audited as `email_marketing.zerobounce.connect` with the
    credit balance (never the key).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingZeroBounceConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingZeroBounce | Error]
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
    body: EmailMarketingZeroBounceConnect,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingZeroBounce | Error | None:
    """Connect (or replace) this organisation's own ZeroBounce API key.

     Gated on `email_marketing.manage`. The key is checked first with ZeroBounce's free credit-balance
    call, then stored in Vault; nothing is stored when the check fails. A key ZeroBounce does not accept
    is refused with `400` (`refusal.campaigns.zerobounceKeyInvalid`); ZeroBounce not answering is `503`
    (`refusal.campaigns.zerobounceUnavailable`), and our secret store not answering is `503`
    (`refusal.campaigns.vaultUnavailable`). Campaigns that were paused waiting for a key
    (`zerobounce_key`) carry on by themselves. Audited as `email_marketing.zerobounce.connect` with the
    credit balance (never the key).

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingZeroBounceConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingZeroBounce | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
