from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_verification_envelope import MarketplaceVerificationEnvelope
from ...models.marketplace_verification_start import MarketplaceVerificationStart
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplaceVerificationStart,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/vendor/verification",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVerificationEnvelope | None:
    if response.status_code == 200:
        response_200 = MarketplaceVerificationEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceVerificationEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationStart,
) -> Response[Error | MarketplaceVerificationEnvelope]:
    """Open the identity file on a track, or edit it.

     Requires `marketplace.sell` in the seller's organisation. **Two tracks, chosen here: individual and
    company.** They are not the same shape with extra fields — the required documents differ, the number
    of natural persons differs (one, versus every beneficial owner over 25%), and the approval rule
    differs, because a company is not verified until every required owner is.

    ⛔ `PUT`, not `POST`: there is exactly one file per seller and sending the form twice must not make
    two. ⛔ Refused once the file is in review or approved — the reviewer approves what they saw.

    Args:
        body (MarketplaceVerificationStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationEnvelope]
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
    body: MarketplaceVerificationStart,
) -> Error | MarketplaceVerificationEnvelope | None:
    """Open the identity file on a track, or edit it.

     Requires `marketplace.sell` in the seller's organisation. **Two tracks, chosen here: individual and
    company.** They are not the same shape with extra fields — the required documents differ, the number
    of natural persons differs (one, versus every beneficial owner over 25%), and the approval rule
    differs, because a company is not verified until every required owner is.

    ⛔ `PUT`, not `POST`: there is exactly one file per seller and sending the form twice must not make
    two. ⛔ Refused once the file is in review or approved — the reviewer approves what they saw.

    Args:
        body (MarketplaceVerificationStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationEnvelope
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationStart,
) -> Response[Error | MarketplaceVerificationEnvelope]:
    """Open the identity file on a track, or edit it.

     Requires `marketplace.sell` in the seller's organisation. **Two tracks, chosen here: individual and
    company.** They are not the same shape with extra fields — the required documents differ, the number
    of natural persons differs (one, versus every beneficial owner over 25%), and the approval rule
    differs, because a company is not verified until every required owner is.

    ⛔ `PUT`, not `POST`: there is exactly one file per seller and sending the form twice must not make
    two. ⛔ Refused once the file is in review or approved — the reviewer approves what they saw.

    Args:
        body (MarketplaceVerificationStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVerificationEnvelope]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVerificationStart,
) -> Error | MarketplaceVerificationEnvelope | None:
    """Open the identity file on a track, or edit it.

     Requires `marketplace.sell` in the seller's organisation. **Two tracks, chosen here: individual and
    company.** They are not the same shape with extra fields — the required documents differ, the number
    of natural persons differs (one, versus every beneficial owner over 25%), and the approval rule
    differs, because a company is not verified until every required owner is.

    ⛔ `PUT`, not `POST`: there is exactly one file per seller and sending the form twice must not make
    two. ⛔ Refused once the file is in review or approved — the reviewer approves what they saw.

    Args:
        body (MarketplaceVerificationStart):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVerificationEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
