from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_google_ads_envelope import AdminGoogleAdsEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/google-ads",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminGoogleAdsEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminGoogleAdsEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminGoogleAdsEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminGoogleAdsEnvelope | Error]:
    """The Google Ads connection — settings, readiness, customer lists, runs, conversions.

     docs/1000 §2. Customer Match lists (active, paying, lapsed) synced daily and sign-up / purchase
    conversions sent server-side from the acquisition ledger. `readiness` names what blocks validate and
    live (refusal codes), so the screen can say what to record next. Never returns an identifier.
    Requires the staff key `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminGoogleAdsEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminGoogleAdsEnvelope | Error | None:
    """The Google Ads connection — settings, readiness, customer lists, runs, conversions.

     docs/1000 §2. Customer Match lists (active, paying, lapsed) synced daily and sign-up / purchase
    conversions sent server-side from the acquisition ledger. `readiness` names what blocks validate and
    live (refusal codes), so the screen can say what to record next. Never returns an identifier.
    Requires the staff key `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminGoogleAdsEnvelope | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminGoogleAdsEnvelope | Error]:
    """The Google Ads connection — settings, readiness, customer lists, runs, conversions.

     docs/1000 §2. Customer Match lists (active, paying, lapsed) synced daily and sign-up / purchase
    conversions sent server-side from the acquisition ledger. `readiness` names what blocks validate and
    live (refusal codes), so the screen can say what to record next. Never returns an identifier.
    Requires the staff key `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminGoogleAdsEnvelope | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminGoogleAdsEnvelope | Error | None:
    """The Google Ads connection — settings, readiness, customer lists, runs, conversions.

     docs/1000 §2. Customer Match lists (active, paying, lapsed) synced daily and sign-up / purchase
    conversions sent server-side from the acquisition ledger. `readiness` names what blocks validate and
    live (refusal codes), so the screen can say what to record next. Never returns an identifier.
    Requires the staff key `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminGoogleAdsEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
