from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_payout_method_envelope import AffiliatePayoutMethodEnvelope
from ...models.confirm_affiliate_payout_method_body import ConfirmAffiliatePayoutMethodBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmAffiliatePayoutMethodBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/affiliate/payout-method/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: ConfirmAffiliatePayoutMethodBody,
) -> Response[AffiliatePayoutMethodEnvelope | Error]:
    """Redeem a payout destination's e-mail confirmation link.

     Gated on `affiliate.manage`. The token only confirms a destination on the signed-in organisation's
    own affiliate account, and expires 48 hours after it was sent. Confirming starts the 48-hour payout
    hold. Audited.

    Args:
        body (ConfirmAffiliatePayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliatePayoutMethodEnvelope | Error]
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
    body: ConfirmAffiliatePayoutMethodBody,
) -> AffiliatePayoutMethodEnvelope | Error | None:
    """Redeem a payout destination's e-mail confirmation link.

     Gated on `affiliate.manage`. The token only confirms a destination on the signed-in organisation's
    own affiliate account, and expires 48 hours after it was sent. Confirming starts the 48-hour payout
    hold. Audited.

    Args:
        body (ConfirmAffiliatePayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliatePayoutMethodEnvelope | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmAffiliatePayoutMethodBody,
) -> Response[AffiliatePayoutMethodEnvelope | Error]:
    """Redeem a payout destination's e-mail confirmation link.

     Gated on `affiliate.manage`. The token only confirms a destination on the signed-in organisation's
    own affiliate account, and expires 48 hours after it was sent. Confirming starts the 48-hour payout
    hold. Audited.

    Args:
        body (ConfirmAffiliatePayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliatePayoutMethodEnvelope | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmAffiliatePayoutMethodBody,
) -> AffiliatePayoutMethodEnvelope | Error | None:
    """Redeem a payout destination's e-mail confirmation link.

     Gated on `affiliate.manage`. The token only confirms a destination on the signed-in organisation's
    own affiliate account, and expires 48 hours after it was sent. Confirming starts the 48-hour payout
    hold. Audited.

    Args:
        body (ConfirmAffiliatePayoutMethodBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliatePayoutMethodEnvelope | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
