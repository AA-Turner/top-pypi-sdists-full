from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.claim_connector_backup_job_body import ClaimConnectorBackupJobBody
from ...models.connector_backup_job import ConnectorBackupJob
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ClaimConnectorBackupJobBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/connector/backup/claim",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConnectorBackupJob | Error | None:
    if response.status_code == 200:
        response_200 = ConnectorBackupJob.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ConnectorBackupJob | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorBackupJobBody | Unset = UNSET,
) -> Response[ConnectorBackupJob | Error]:
    """Ask whether a backup is due — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by session, authorised by a per-site bearer token** minted when the customer
    connected the site. The caller is PHP on a server we have never seen and has no session with us.

    Returns either a job (`job_id` plus a short-lived presigned upload URL) or an empty object meaning
    *nothing due*. The plugin polls hourly and streams the archive straight to object storage, so it
    never passes through our servers.

    ⛔ **A wrong or unknown token returns `200` with an empty body, exactly like "nothing due".** That is
    deliberate and is the opposite of what an API normally does: a `401` would confirm to an
    unauthenticated caller that a given site is enrolled for backups, and this route is reachable by
    anyone. The plugin cannot tell the two apart either, and does not need to.

    Args:
        body (ClaimConnectorBackupJobBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectorBackupJob | Error]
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
    body: ClaimConnectorBackupJobBody | Unset = UNSET,
) -> ConnectorBackupJob | Error | None:
    """Ask whether a backup is due — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by session, authorised by a per-site bearer token** minted when the customer
    connected the site. The caller is PHP on a server we have never seen and has no session with us.

    Returns either a job (`job_id` plus a short-lived presigned upload URL) or an empty object meaning
    *nothing due*. The plugin polls hourly and streams the archive straight to object storage, so it
    never passes through our servers.

    ⛔ **A wrong or unknown token returns `200` with an empty body, exactly like "nothing due".** That is
    deliberate and is the opposite of what an API normally does: a `401` would confirm to an
    unauthenticated caller that a given site is enrolled for backups, and this route is reachable by
    anyone. The plugin cannot tell the two apart either, and does not need to.

    Args:
        body (ClaimConnectorBackupJobBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectorBackupJob | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorBackupJobBody | Unset = UNSET,
) -> Response[ConnectorBackupJob | Error]:
    """Ask whether a backup is due — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by session, authorised by a per-site bearer token** minted when the customer
    connected the site. The caller is PHP on a server we have never seen and has no session with us.

    Returns either a job (`job_id` plus a short-lived presigned upload URL) or an empty object meaning
    *nothing due*. The plugin polls hourly and streams the archive straight to object storage, so it
    never passes through our servers.

    ⛔ **A wrong or unknown token returns `200` with an empty body, exactly like "nothing due".** That is
    deliberate and is the opposite of what an API normally does: a `401` would confirm to an
    unauthenticated caller that a given site is enrolled for backups, and this route is reachable by
    anyone. The plugin cannot tell the two apart either, and does not need to.

    Args:
        body (ClaimConnectorBackupJobBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConnectorBackupJob | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClaimConnectorBackupJobBody | Unset = UNSET,
) -> ConnectorBackupJob | Error | None:
    """Ask whether a backup is due — called by the Zinn® WordPress connector plugin.

     **Unauthenticated by session, authorised by a per-site bearer token** minted when the customer
    connected the site. The caller is PHP on a server we have never seen and has no session with us.

    Returns either a job (`job_id` plus a short-lived presigned upload URL) or an empty object meaning
    *nothing due*. The plugin polls hourly and streams the archive straight to object storage, so it
    never passes through our servers.

    ⛔ **A wrong or unknown token returns `200` with an empty body, exactly like "nothing due".** That is
    deliberate and is the opposite of what an API normally does: a `401` would confirm to an
    unauthenticated caller that a given site is enrolled for backups, and this route is reachable by
    anyone. The plugin cannot tell the two apart either, and does not need to.

    Args:
        body (ClaimConnectorBackupJobBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConnectorBackupJob | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
