from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_ads_rsa_tests_response_200 import ListAdsRsaTestsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/rsa-tests".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ListAdsRsaTestsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsRsaTestsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ListAdsRsaTestsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | ListAdsRsaTestsResponse200]:
    """RSA A/B tests — variants rotated, winners called at the customer's confidence (za-197).

     Gated on `ads.view`. Reads only Zinn® Ads' own rows (no network request, nothing spent). The tests
    themselves run in the connection's daily audit: an ad group with two enabled responsive search ads
    is rotated evenly through the `campaigns` mode, measured from the day rotation is even, and a winner
    is called only when both variants have the minimum impressions and clicks, the minimum days have
    passed and a two-sided two-proportion test is below 1 - confidence. The swap (pause the loser, add a
    new challenger built from the winner without its weakest assets) goes through the `ads` mode and the
    za-171 gate. `settings` are the connection's stored values, `recommended` what "Reset to
    recommended" restores; edit them with `PATCH /v1/ads/connections/{connection_id}`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListAdsRsaTestsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | ListAdsRsaTestsResponse200 | None:
    """RSA A/B tests — variants rotated, winners called at the customer's confidence (za-197).

     Gated on `ads.view`. Reads only Zinn® Ads' own rows (no network request, nothing spent). The tests
    themselves run in the connection's daily audit: an ad group with two enabled responsive search ads
    is rotated evenly through the `campaigns` mode, measured from the day rotation is even, and a winner
    is called only when both variants have the minimum impressions and clicks, the minimum days have
    passed and a two-sided two-proportion test is below 1 - confidence. The swap (pause the loser, add a
    new challenger built from the winner without its weakest assets) goes through the `ads` mode and the
    za-171 gate. `settings` are the connection's stored values, `recommended` what "Reset to
    recommended" restores; edit them with `PATCH /v1/ads/connections/{connection_id}`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListAdsRsaTestsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | ListAdsRsaTestsResponse200]:
    """RSA A/B tests — variants rotated, winners called at the customer's confidence (za-197).

     Gated on `ads.view`. Reads only Zinn® Ads' own rows (no network request, nothing spent). The tests
    themselves run in the connection's daily audit: an ad group with two enabled responsive search ads
    is rotated evenly through the `campaigns` mode, measured from the day rotation is even, and a winner
    is called only when both variants have the minimum impressions and clicks, the minimum days have
    passed and a two-sided two-proportion test is below 1 - confidence. The swap (pause the loser, add a
    new challenger built from the winner without its weakest assets) goes through the `ads` mode and the
    za-171 gate. `settings` are the connection's stored values, `recommended` what "Reset to
    recommended" restores; edit them with `PATCH /v1/ads/connections/{connection_id}`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ListAdsRsaTestsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | ListAdsRsaTestsResponse200 | None:
    """RSA A/B tests — variants rotated, winners called at the customer's confidence (za-197).

     Gated on `ads.view`. Reads only Zinn® Ads' own rows (no network request, nothing spent). The tests
    themselves run in the connection's daily audit: an ad group with two enabled responsive search ads
    is rotated evenly through the `campaigns` mode, measured from the day rotation is even, and a winner
    is called only when both variants have the minimum impressions and clicks, the minimum days have
    passed and a two-sided two-proportion test is below 1 - confidence. The swap (pause the loser, add a
    new challenger built from the winner without its weakest assets) goes through the `ads` mode and the
    za-171 gate. `settings` are the connection's stored values, `recommended` what "Reset to
    recommended" restores; edit them with `PATCH /v1/ads/connections/{connection_id}`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ListAdsRsaTestsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
