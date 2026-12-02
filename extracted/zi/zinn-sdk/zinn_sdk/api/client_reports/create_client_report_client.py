from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_client import ClientReportClient
from ...models.client_report_client_input import ClientReportClientInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ClientReportClientInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/clients",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportClient | Error | None:
    if response.status_code == 201:
        response_201 = ClientReportClient.from_dict(response.json())

        return response_201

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
) -> Response[ClientReportClient | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientReportClientInput,
) -> Response[ClientReportClient | Error]:
    """Add a client, the domains a report covers, who receives it and how often.

     ⛔ Refused past the clients your plan covers (5 / 25 / 100, plus packs). Empty `domains` means the
    report covers everything this account tracks. `locale` is the CLIENT's language — the report and its
    e-mail are written in it. Requires `sites.create`.

    Args:
        body (ClientReportClientInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportClient | Error]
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
    body: ClientReportClientInput,
) -> ClientReportClient | Error | None:
    """Add a client, the domains a report covers, who receives it and how often.

     ⛔ Refused past the clients your plan covers (5 / 25 / 100, plus packs). Empty `domains` means the
    report covers everything this account tracks. `locale` is the CLIENT's language — the report and its
    e-mail are written in it. Requires `sites.create`.

    Args:
        body (ClientReportClientInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportClient | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientReportClientInput,
) -> Response[ClientReportClient | Error]:
    """Add a client, the domains a report covers, who receives it and how often.

     ⛔ Refused past the clients your plan covers (5 / 25 / 100, plus packs). Empty `domains` means the
    report covers everything this account tracks. `locale` is the CLIENT's language — the report and its
    e-mail are written in it. Requires `sites.create`.

    Args:
        body (ClientReportClientInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportClient | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClientReportClientInput,
) -> ClientReportClient | Error | None:
    """Add a client, the domains a report covers, who receives it and how often.

     ⛔ Refused past the clients your plan covers (5 / 25 / 100, plus packs). Empty `domains` means the
    report covers everything this account tracks. `locale` is the CLIENT's language — the report and its
    e-mail are written in it. Requires `sites.create`.

    Args:
        body (ClientReportClientInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportClient | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
