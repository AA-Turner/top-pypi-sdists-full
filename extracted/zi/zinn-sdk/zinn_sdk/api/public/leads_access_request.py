from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.leads_privacy_accepted import LeadsPrivacyAccepted
from ...models.leads_privacy_request import LeadsPrivacyRequest
from ...types import Response


def _get_kwargs(
    *,
    body: LeadsPrivacyRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/leads/access-request",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadsPrivacyAccepted | None:
    if response.status_code == 202:
        response_202 = LeadsPrivacyAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadsPrivacyAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPrivacyRequest,
) -> Response[Error | LeadsPrivacyAccepted]:
    """E-mail an address what Zinn® Leads holds about it — no account.

     GDPR Art. 15. The answer (name, job title, businesses, which Zinn® project collected it, first
    collected date, or "we hold nothing") is mailed ONLY to the address itself, never shown to whoever
    typed it. One mail per address per day.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (1,000/hour) budget, a honeypot, Turnstile,
    then the per-address daily budget (`429`).

    Args:
        body (LeadsPrivacyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsPrivacyAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPrivacyRequest,
) -> Error | LeadsPrivacyAccepted | None:
    """E-mail an address what Zinn® Leads holds about it — no account.

     GDPR Art. 15. The answer (name, job title, businesses, which Zinn® project collected it, first
    collected date, or "we hold nothing") is mailed ONLY to the address itself, never shown to whoever
    typed it. One mail per address per day.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (1,000/hour) budget, a honeypot, Turnstile,
    then the per-address daily budget (`429`).

    Args:
        body (LeadsPrivacyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsPrivacyAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPrivacyRequest,
) -> Response[Error | LeadsPrivacyAccepted]:
    """E-mail an address what Zinn® Leads holds about it — no account.

     GDPR Art. 15. The answer (name, job title, businesses, which Zinn® project collected it, first
    collected date, or "we hold nothing") is mailed ONLY to the address itself, never shown to whoever
    typed it. One mail per address per day.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (1,000/hour) budget, a honeypot, Turnstile,
    then the per-address daily budget (`429`).

    Args:
        body (LeadsPrivacyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsPrivacyAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsPrivacyRequest,
) -> Error | LeadsPrivacyAccepted | None:
    """E-mail an address what Zinn® Leads holds about it — no account.

     GDPR Art. 15. The answer (name, job title, businesses, which Zinn® project collected it, first
    collected date, or "we hold nothing") is mailed ONLY to the address itself, never shown to whoever
    typed it. One mail per address per day.

    **Anonymous.** A fail-closed per-IP (5/hour) and global (1,000/hour) budget, a honeypot, Turnstile,
    then the per-address daily budget (`429`).

    Args:
        body (LeadsPrivacyRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsPrivacyAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
