from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_controls import AdsControls
from ...models.error import Error
from ...models.update_ads_controls_body import UpdateAdsControlsBody
from ...types import Response


def _get_kwargs(
    *,
    body: UpdateAdsControlsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/controls",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsControls | Error | None:
    if response.status_code == 200:
        response_200 = AdsControls.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsControls | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsControlsBody,
) -> Response[AdsControls | Error]:
    """Turn the organisation's kill switch or daily e-mail on or off.

     Gated on `ads.manage`; audit action `ads.controls_update`. With `killed: true` nothing is written to
    any of the organisation's ad accounts (Undo still works).

    Args:
        body (UpdateAdsControlsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsControls | Error]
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
    body: UpdateAdsControlsBody,
) -> AdsControls | Error | None:
    """Turn the organisation's kill switch or daily e-mail on or off.

     Gated on `ads.manage`; audit action `ads.controls_update`. With `killed: true` nothing is written to
    any of the organisation's ad accounts (Undo still works).

    Args:
        body (UpdateAdsControlsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsControls | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsControlsBody,
) -> Response[AdsControls | Error]:
    """Turn the organisation's kill switch or daily e-mail on or off.

     Gated on `ads.manage`; audit action `ads.controls_update`. With `killed: true` nothing is written to
    any of the organisation's ad accounts (Undo still works).

    Args:
        body (UpdateAdsControlsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsControls | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsControlsBody,
) -> AdsControls | Error | None:
    """Turn the organisation's kill switch or daily e-mail on or off.

     Gated on `ads.manage`; audit action `ads.controls_update`. With `killed: true` nothing is written to
    any of the organisation's ad accounts (Undo still works).

    Args:
        body (UpdateAdsControlsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsControls | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
