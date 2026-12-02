from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.footprint_overview import FootprintOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/footprint",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FootprintOverview | None:
    if response.status_code == 200:
        response_200 = FootprintOverview.from_dict(response.json())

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
) -> Response[Error | FootprintOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FootprintOverview]:
    """The footprint checker for this organisation — allowances, sites and latest verdict.

     Whether the PBN footprint checker is on for this organisation, how often it runs on its own
    (`cadence_days`), how many sites hosted elsewhere it may include and how many on-demand checks
    remain this month, the external sites added, the latest finished check and any check still running,
    and the score over time.

    Every site hosted with us is always included and never counts against `external_allowance`. `-1` in
    an allowance means unlimited, and the matching `*_remaining` field is then `null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FootprintOverview | None:
    """The footprint checker for this organisation — allowances, sites and latest verdict.

     Whether the PBN footprint checker is on for this organisation, how often it runs on its own
    (`cadence_days`), how many sites hosted elsewhere it may include and how many on-demand checks
    remain this month, the external sites added, the latest finished check and any check still running,
    and the score over time.

    Every site hosted with us is always included and never counts against `external_allowance`. `-1` in
    an allowance means unlimited, and the matching `*_remaining` field is then `null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FootprintOverview]:
    """The footprint checker for this organisation — allowances, sites and latest verdict.

     Whether the PBN footprint checker is on for this organisation, how often it runs on its own
    (`cadence_days`), how many sites hosted elsewhere it may include and how many on-demand checks
    remain this month, the external sites added, the latest finished check and any check still running,
    and the score over time.

    Every site hosted with us is always included and never counts against `external_allowance`. `-1` in
    an allowance means unlimited, and the matching `*_remaining` field is then `null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | FootprintOverview | None:
    """The footprint checker for this organisation — allowances, sites and latest verdict.

     Whether the PBN footprint checker is on for this organisation, how often it runs on its own
    (`cadence_days`), how many sites hosted elsewhere it may include and how many on-demand checks
    remain this month, the external sites added, the latest finished check and any check still running,
    and the score over time.

    Every site hosted with us is always included and never counts against `external_allowance`. `-1` in
    an allowance means unlimited, and the matching `*_remaining` field is then `null`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
