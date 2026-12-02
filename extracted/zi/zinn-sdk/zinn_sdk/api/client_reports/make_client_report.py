from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_report import ClientReport
from ...models.error import Error
from ...models.make_client_report_body import MakeClientReportBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    client_id: UUID,
    *,
    body: MakeClientReportBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/client-reports/clients/{client_id}/reports".format(
            client_id=quote(str(client_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ClientReport | Error | None:
    if response.status_code == 202:
        response_202 = ClientReport.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ClientReport | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MakeClientReportBody | Unset = UNSET,
) -> Response[ClientReport | Error]:
    """Make a report for this client now.

     Counted against this month's reports at once; built in the background from data already collected
    (no supplier is called) and ready in seconds — poll `GET /v1/client-reports/reports/{report_id}`
    until `state` is `ready`. A report that fails is not counted. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (MakeClientReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReport | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MakeClientReportBody | Unset = UNSET,
) -> ClientReport | Error | None:
    """Make a report for this client now.

     Counted against this month's reports at once; built in the background from data already collected
    (no supplier is called) and ready in seconds — poll `GET /v1/client-reports/reports/{report_id}`
    until `state` is `ready`. A report that fails is not counted. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (MakeClientReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReport | Error
    """

    return sync_detailed(
        client_id=client_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MakeClientReportBody | Unset = UNSET,
) -> Response[ClientReport | Error]:
    """Make a report for this client now.

     Counted against this month's reports at once; built in the background from data already collected
    (no supplier is called) and ready in seconds — poll `GET /v1/client-reports/reports/{report_id}`
    until `state` is `ready`. A report that fails is not counted. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (MakeClientReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientReport | Error]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    client_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MakeClientReportBody | Unset = UNSET,
) -> ClientReport | Error | None:
    """Make a report for this client now.

     Counted against this month's reports at once; built in the background from data already collected
    (no supplier is called) and ready in seconds — poll `GET /v1/client-reports/reports/{report_id}`
    until `state` is `ready`. A report that fails is not counted. Requires `sites.create`.

    Args:
        client_id (UUID):
        body (MakeClientReportBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientReport | Error
    """

    return (
        await asyncio_detailed(
            client_id=client_id,
            client=client,
            body=body,
        )
    ).parsed
