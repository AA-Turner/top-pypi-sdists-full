from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_call_number import AdsCallNumber
from ...models.error import Error
from ...models.update_ads_call_number_body import UpdateAdsCallNumberBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    number_id: UUID,
    *,
    body: UpdateAdsCallNumberBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/call-numbers/{number_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            number_id=quote(str(number_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsCallNumber | Error | None:
    if response.status_code == 200:
        response_200 = AdsCallNumber.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsCallNumber | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    number_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsCallNumberBody,
) -> Response[AdsCallNumber | Error]:
    """Change where a tracking number forwards, or its name (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_updated`.

    Args:
        connection_id (UUID):
        number_id (UUID):
        body (UpdateAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumber | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        number_id=number_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    number_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsCallNumberBody,
) -> AdsCallNumber | Error | None:
    """Change where a tracking number forwards, or its name (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_updated`.

    Args:
        connection_id (UUID):
        number_id (UUID):
        body (UpdateAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumber | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        number_id=number_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    number_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsCallNumberBody,
) -> Response[AdsCallNumber | Error]:
    """Change where a tracking number forwards, or its name (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_updated`.

    Args:
        connection_id (UUID):
        number_id (UUID):
        body (UpdateAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumber | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        number_id=number_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    number_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateAdsCallNumberBody,
) -> AdsCallNumber | Error | None:
    """Change where a tracking number forwards, or its name (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_updated`.

    Args:
        connection_id (UUID):
        number_id (UUID):
        body (UpdateAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumber | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            number_id=number_id,
            client=client,
            body=body,
        )
    ).parsed
