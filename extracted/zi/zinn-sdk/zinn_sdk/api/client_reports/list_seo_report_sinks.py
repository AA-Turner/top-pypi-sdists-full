from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_sink_page import ClientReportSinkPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    client_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/client-reports/sinks",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportSinkPage | Error | None:
    if response.status_code == 200:
        response_200 = ClientReportSinkPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ClientReportSinkPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    client_id: UUID | Unset = UNSET,
) -> Response[ClientReportSinkPage | Error]:
    """Google Sheets and Drive connections that receive clients' reports.

     Zinn® SEO stage E5. Disconnected ones are left out. Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        client_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSinkPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        client_id=client_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    client_id: UUID | Unset = UNSET,
) -> ClientReportSinkPage | Error | None:
    """Google Sheets and Drive connections that receive clients' reports.

     Zinn® SEO stage E5. Disconnected ones are left out. Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        client_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSinkPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        client_id=client_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    client_id: UUID | Unset = UNSET,
) -> Response[ClientReportSinkPage | Error]:
    """Google Sheets and Drive connections that receive clients' reports.

     Zinn® SEO stage E5. Disconnected ones are left out. Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        client_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSinkPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        client_id=client_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    client_id: UUID | Unset = UNSET,
) -> ClientReportSinkPage | Error | None:
    """Google Sheets and Drive connections that receive clients' reports.

     Zinn® SEO stage E5. Disconnected ones are left out. Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        client_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSinkPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            client_id=client_id,
        )
    ).parsed
