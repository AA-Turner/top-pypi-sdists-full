from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.complete_connector_backup_job_response_200 import CompleteConnectorBackupJobResponse200
from ...models.connector_backup_completion import ConnectorBackupCompletion
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConnectorBackupCompletion,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connector/backup/complete",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CompleteConnectorBackupJobResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = CompleteConnectorBackupJobResponse200.from_dict(response.json())

        return response_200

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
) -> Response[CompleteConnectorBackupJobResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectorBackupCompletion,
) -> Response[CompleteConnectorBackupJobResponse200 | Error]:
    """Report a finished backup — called by the Zinn® WordPress connector plugin.

     Settles the job the plugin claimed. Same bearer token, same silent treatment of an unknown one.

    ⛔ **The reported `size_bytes` is a cross-check, not the record.** We HEAD the stored object
    ourselves, because a truncated upload that reports success is indistinguishable from a good one
    until somebody tries to restore it — and because a site could otherwise report `uploaded` having
    written nothing, leaving a restore button over an object that does not exist.

    A `failed` report settles the row so it is not left running for ever. The detail is kept for staff
    and never shown to the customer: it is untranslated English and can carry a filesystem path from
    their server.

    Args:
        body (ConnectorBackupCompletion):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CompleteConnectorBackupJobResponse200 | Error]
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
    body: ConnectorBackupCompletion,
) -> CompleteConnectorBackupJobResponse200 | Error | None:
    """Report a finished backup — called by the Zinn® WordPress connector plugin.

     Settles the job the plugin claimed. Same bearer token, same silent treatment of an unknown one.

    ⛔ **The reported `size_bytes` is a cross-check, not the record.** We HEAD the stored object
    ourselves, because a truncated upload that reports success is indistinguishable from a good one
    until somebody tries to restore it — and because a site could otherwise report `uploaded` having
    written nothing, leaving a restore button over an object that does not exist.

    A `failed` report settles the row so it is not left running for ever. The detail is kept for staff
    and never shown to the customer: it is untranslated English and can carry a filesystem path from
    their server.

    Args:
        body (ConnectorBackupCompletion):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CompleteConnectorBackupJobResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectorBackupCompletion,
) -> Response[CompleteConnectorBackupJobResponse200 | Error]:
    """Report a finished backup — called by the Zinn® WordPress connector plugin.

     Settles the job the plugin claimed. Same bearer token, same silent treatment of an unknown one.

    ⛔ **The reported `size_bytes` is a cross-check, not the record.** We HEAD the stored object
    ourselves, because a truncated upload that reports success is indistinguishable from a good one
    until somebody tries to restore it — and because a site could otherwise report `uploaded` having
    written nothing, leaving a restore button over an object that does not exist.

    A `failed` report settles the row so it is not left running for ever. The detail is kept for staff
    and never shown to the customer: it is untranslated English and can carry a filesystem path from
    their server.

    Args:
        body (ConnectorBackupCompletion):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CompleteConnectorBackupJobResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConnectorBackupCompletion,
) -> CompleteConnectorBackupJobResponse200 | Error | None:
    """Report a finished backup — called by the Zinn® WordPress connector plugin.

     Settles the job the plugin claimed. Same bearer token, same silent treatment of an unknown one.

    ⛔ **The reported `size_bytes` is a cross-check, not the record.** We HEAD the stored object
    ourselves, because a truncated upload that reports success is indistinguishable from a good one
    until somebody tries to restore it — and because a site could otherwise report `uploaded` having
    written nothing, leaving a restore button over an object that does not exist.

    A `failed` report settles the row so it is not left running for ever. The detail is kept for staff
    and never shown to the customer: it is untranslated English and can carry a filesystem path from
    their server.

    Args:
        body (ConnectorBackupCompletion):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CompleteConnectorBackupJobResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
