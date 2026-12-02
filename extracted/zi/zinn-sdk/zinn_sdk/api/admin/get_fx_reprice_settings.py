from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_fx_reprice_settings_response_200 import GetFxRepriceSettingsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fx/reprice-settings",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetFxRepriceSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetFxRepriceSettingsResponse200.from_dict(response.json())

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
) -> Response[Error | GetFxRepriceSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetFxRepriceSettingsResponse200]:
    """The FX re-price threshold (staff).

     How far a derived local price must move before the hourly FX refresh re-prices it, in basis points
    (200 = 2%, the default). A stored price is kept until the newly derived one differs from it by at
    least this much, anchored to the stored price so drift is never lost; a USD base-price edit re-
    prices at once. The country sites and checkout read the same stored row, so the shown price always
    equals the charged one. Staff only plus `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFxRepriceSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetFxRepriceSettingsResponse200 | None:
    """The FX re-price threshold (staff).

     How far a derived local price must move before the hourly FX refresh re-prices it, in basis points
    (200 = 2%, the default). A stored price is kept until the newly derived one differs from it by at
    least this much, anchored to the stored price so drift is never lost; a USD base-price edit re-
    prices at once. The country sites and checkout read the same stored row, so the shown price always
    equals the charged one. Staff only plus `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFxRepriceSettingsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetFxRepriceSettingsResponse200]:
    """The FX re-price threshold (staff).

     How far a derived local price must move before the hourly FX refresh re-prices it, in basis points
    (200 = 2%, the default). A stored price is kept until the newly derived one differs from it by at
    least this much, anchored to the stored price so drift is never lost; a USD base-price edit re-
    prices at once. The country sites and checkout read the same stored row, so the shown price always
    equals the charged one. Staff only plus `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetFxRepriceSettingsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetFxRepriceSettingsResponse200 | None:
    """The FX re-price threshold (staff).

     How far a derived local price must move before the hourly FX refresh re-prices it, in basis points
    (200 = 2%, the default). A stored price is kept until the newly derived one differs from it by at
    least this much, anchored to the stored price so drift is never lost; a USD base-price edit re-
    prices at once. The country sites and checkout read the same stored row, so the shown price always
    equals the charged one. Staff only plus `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetFxRepriceSettingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
