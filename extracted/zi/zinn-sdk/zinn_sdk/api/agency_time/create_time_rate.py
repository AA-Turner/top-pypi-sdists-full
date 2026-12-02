from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_rate import TimeRate
from ...models.time_rate_create import TimeRateCreate
from ...types import Response


def _get_kwargs(
    *,
    body: TimeRateCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/time/rates",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeRate | None:
    if response.status_code == 201:
        response_201 = TimeRate.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TimeRate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeRateCreate,
) -> Response[Error | TimeRate]:
    """Set a rate.

     `amount_minor` is the price of ONE HOUR for `kind: hourly`, and the price of the whole job for
    `kind: fixed`.

    ⛔ A fixed price is billed **once** for the task it is set on, however many hours are logged against
    it — the minutes are still recorded and reported, they simply do not each carry money. It is not "an
    hourly rate of zero".

    Args:
        body (TimeRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRate]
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
    body: TimeRateCreate,
) -> Error | TimeRate | None:
    """Set a rate.

     `amount_minor` is the price of ONE HOUR for `kind: hourly`, and the price of the whole job for
    `kind: fixed`.

    ⛔ A fixed price is billed **once** for the task it is set on, however many hours are logged against
    it — the minutes are still recorded and reported, they simply do not each carry money. It is not "an
    hourly rate of zero".

    Args:
        body (TimeRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRate
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeRateCreate,
) -> Response[Error | TimeRate]:
    """Set a rate.

     `amount_minor` is the price of ONE HOUR for `kind: hourly`, and the price of the whole job for
    `kind: fixed`.

    ⛔ A fixed price is billed **once** for the task it is set on, however many hours are logged against
    it — the minutes are still recorded and reported, they simply do not each carry money. It is not "an
    hourly rate of zero".

    Args:
        body (TimeRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeRate]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TimeRateCreate,
) -> Error | TimeRate | None:
    """Set a rate.

     `amount_minor` is the price of ONE HOUR for `kind: hourly`, and the price of the whole job for
    `kind: fixed`.

    ⛔ A fixed price is billed **once** for the task it is set on, however many hours are logged against
    it — the minutes are still recorded and reported, they simply do not each carry money. It is not "an
    hourly rate of zero".

    Args:
        body (TimeRateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeRate
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
