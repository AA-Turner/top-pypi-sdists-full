from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fx_status import FxStatus
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fx/status",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FxStatus | None:
    if response.status_code == 200:
        response_200 = FxStatus.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | FxStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FxStatus]:
    """FX pipeline health.

     Is the exchange-rate table fresh, and if not, why. Staff only plus `platform.observability.read`.

    Stale FX is a money bug that is otherwise silent: every non-USD price on the marketing site,
    dashboard and checkout converts through this table, so a refresh that quietly stopped charges
    customers the wrong amount while nothing errors. Two independent facts are reported and never
    conflated — `stale` comes from the DATA (the newest stored rate's age, against a two-hour window on
    an hourly schedule), while `last_error` comes from the REFRESH LOG and is the early warning hours
    before the data itself goes stale.

    `last_error` is the error of the **most recent attempt, and only if that attempt failed**. A failure
    followed by a success is history, not a live warning. Reads no external service and does not need
    Temporal — the moment this answer matters most is an incident, which is exactly when Temporal may be
    down.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FxStatus]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FxStatus | None:
    """FX pipeline health.

     Is the exchange-rate table fresh, and if not, why. Staff only plus `platform.observability.read`.

    Stale FX is a money bug that is otherwise silent: every non-USD price on the marketing site,
    dashboard and checkout converts through this table, so a refresh that quietly stopped charges
    customers the wrong amount while nothing errors. Two independent facts are reported and never
    conflated — `stale` comes from the DATA (the newest stored rate's age, against a two-hour window on
    an hourly schedule), while `last_error` comes from the REFRESH LOG and is the early warning hours
    before the data itself goes stale.

    `last_error` is the error of the **most recent attempt, and only if that attempt failed**. A failure
    followed by a success is history, not a live warning. Reads no external service and does not need
    Temporal — the moment this answer matters most is an incident, which is exactly when Temporal may be
    down.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FxStatus
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FxStatus]:
    """FX pipeline health.

     Is the exchange-rate table fresh, and if not, why. Staff only plus `platform.observability.read`.

    Stale FX is a money bug that is otherwise silent: every non-USD price on the marketing site,
    dashboard and checkout converts through this table, so a refresh that quietly stopped charges
    customers the wrong amount while nothing errors. Two independent facts are reported and never
    conflated — `stale` comes from the DATA (the newest stored rate's age, against a two-hour window on
    an hourly schedule), while `last_error` comes from the REFRESH LOG and is the early warning hours
    before the data itself goes stale.

    `last_error` is the error of the **most recent attempt, and only if that attempt failed**. A failure
    followed by a success is history, not a live warning. Reads no external service and does not need
    Temporal — the moment this answer matters most is an incident, which is exactly when Temporal may be
    down.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FxStatus]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FxStatus | None:
    """FX pipeline health.

     Is the exchange-rate table fresh, and if not, why. Staff only plus `platform.observability.read`.

    Stale FX is a money bug that is otherwise silent: every non-USD price on the marketing site,
    dashboard and checkout converts through this table, so a refresh that quietly stopped charges
    customers the wrong amount while nothing errors. Two independent facts are reported and never
    conflated — `stale` comes from the DATA (the newest stored rate's age, against a two-hour window on
    an hourly schedule), while `last_error` comes from the REFRESH LOG and is the early warning hours
    before the data itself goes stale.

    `last_error` is the error of the **most recent attempt, and only if that attempt failed**. A failure
    followed by a success is history, not a live warning. Reads no external service and does not need
    Temporal — the moment this answer matters most is an incident, which is exactly when Temporal may be
    down.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FxStatus
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
