from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report_sink import ClientReportSink
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    sink_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/client-reports/sinks/{sink_id}".format(
            sink_id=quote(str(sink_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientReportSink | Error | None:
    if response.status_code == 200:
        response_200 = ClientReportSink.from_dict(response.json())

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
) -> Response[ClientReportSink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sink_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientReportSink | Error]:
    """Stop copying reports there and forget the Google access.

     The spreadsheet or folder stays in the Google account — it is the customer's. ⭐ We delete our copy
    of the access rather than revoking it at Google, because revoking withdraws the whole account's
    grant (other clients' connections made with the same account included); the person can remove the
    app's access in their Google account at any time. Requires `sites.create`.

    Args:
        sink_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSink | Error]
    """

    kwargs = _get_kwargs(
        sink_id=sink_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sink_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClientReportSink | Error | None:
    """Stop copying reports there and forget the Google access.

     The spreadsheet or folder stays in the Google account — it is the customer's. ⭐ We delete our copy
    of the access rather than revoking it at Google, because revoking withdraws the whole account's
    grant (other clients' connections made with the same account included); the person can remove the
    app's access in their Google account at any time. Requires `sites.create`.

    Args:
        sink_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSink | Error
    """

    return sync_detailed(
        sink_id=sink_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    sink_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ClientReportSink | Error]:
    """Stop copying reports there and forget the Google access.

     The spreadsheet or folder stays in the Google account — it is the customer's. ⭐ We delete our copy
    of the access rather than revoking it at Google, because revoking withdraws the whole account's
    grant (other clients' connections made with the same account included); the person can remove the
    app's access in their Google account at any time. Requires `sites.create`.

    Args:
        sink_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReportSink | Error]
    """

    kwargs = _get_kwargs(
        sink_id=sink_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sink_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ClientReportSink | Error | None:
    """Stop copying reports there and forget the Google access.

     The spreadsheet or folder stays in the Google account — it is the customer's. ⭐ We delete our copy
    of the access rather than revoking it at Google, because revoking withdraws the whole account's
    grant (other clients' connections made with the same account included); the person can remove the
    app's access in their Google account at any time. Requires `sites.create`.

    Args:
        sink_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReportSink | Error
    """

    return (
        await asyncio_detailed(
            sink_id=sink_id,
            client=client,
        )
    ).parsed
