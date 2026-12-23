from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_payout_method_envelope import AffiliatePayoutMethodEnvelope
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
        "url": "/v1/affiliate/payout-method",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AffiliatePayoutMethodEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AffiliatePayoutMethodEnvelope.from_dict(response.json())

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
) -> Response[AffiliatePayoutMethodEnvelope | Error]:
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
) -> Response[AffiliatePayoutMethodEnvelope | Error]:
    """Where your affiliate cash payouts go (masked).

     Gated on `affiliate.view`. Returns `method: null` until a destination is saved. The destination is
    always MASKED; the raw PayPal address or bank account never leaves the engine. A destination is
    `payable` only once its e-mail link is confirmed and its 48-hour hold (`hold_until`) has passed
    (AF-1-09).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliatePayoutMethodEnvelope | Error]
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
) -> AffiliatePayoutMethodEnvelope | Error | None:
    """Where your affiliate cash payouts go (masked).

     Gated on `affiliate.view`. Returns `method: null` until a destination is saved. The destination is
    always MASKED; the raw PayPal address or bank account never leaves the engine. A destination is
    `payable` only once its e-mail link is confirmed and its 48-hour hold (`hold_until`) has passed
    (AF-1-09).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliatePayoutMethodEnvelope | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AffiliatePayoutMethodEnvelope | Error]:
    """Where your affiliate cash payouts go (masked).

     Gated on `affiliate.view`. Returns `method: null` until a destination is saved. The destination is
    always MASKED; the raw PayPal address or bank account never leaves the engine. A destination is
    `payable` only once its e-mail link is confirmed and its 48-hour hold (`hold_until`) has passed
    (AF-1-09).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliatePayoutMethodEnvelope | Error]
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
) -> AffiliatePayoutMethodEnvelope | Error | None:
    """Where your affiliate cash payouts go (masked).

     Gated on `affiliate.view`. Returns `method: null` until a destination is saved. The destination is
    always MASKED; the raw PayPal address or bank account never leaves the engine. A destination is
    `payable` only once its e-mail link is confirmed and its 48-hour hold (`hold_until`) has passed
    (AF-1-09).

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliatePayoutMethodEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
