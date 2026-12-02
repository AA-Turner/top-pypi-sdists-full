from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_reports_overview import ClientReportsOverview
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/client-reports/overview",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportsOverview | Error | None:
    if response.status_code == 200:
        response_200 = ClientReportsOverview.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ClientReportsOverview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientReportsOverview | Error]:
    """What your Client Reports plan allows, and which report sections have data.

     The allowance (clients, reports this month, looks, share-link life, own sender) read from the SAME
    helper the point of spend asks, so the screen and the refusal cannot disagree. `sections_with_data`
    names the sections that would print something today. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportsOverview | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> ClientReportsOverview | Error | None:
    """What your Client Reports plan allows, and which report sections have data.

     The allowance (clients, reports this month, looks, share-link life, own sender) read from the SAME
    helper the point of spend asks, so the screen and the refusal cannot disagree. `sections_with_data`
    names the sections that would print something today. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportsOverview | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientReportsOverview | Error]:
    """What your Client Reports plan allows, and which report sections have data.

     The allowance (clients, reports this month, looks, share-link life, own sender) read from the SAME
    helper the point of spend asks, so the screen and the refusal cannot disagree. `sections_with_data`
    names the sections that would print something today. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportsOverview | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> ClientReportsOverview | Error | None:
    """What your Client Reports plan allows, and which report sections have data.

     The allowance (clients, reports this month, looks, share-link life, own sender) read from the SAME
    helper the point of spend asks, so the screen and the refusal cannot disagree. `sections_with_data`
    names the sections that would print something today. Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportsOverview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
