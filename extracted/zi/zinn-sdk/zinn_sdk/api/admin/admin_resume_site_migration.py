from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_resume_site_migration_response_202 import AdminResumeSiteMigrationResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    job_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/site-migrations/{job_id}/resume".format(
            job_id=quote(str(job_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminResumeSiteMigrationResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = AdminResumeSiteMigrationResponse202.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminResumeSiteMigrationResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminResumeSiteMigrationResponse202 | Error]:
    """Resume a stalled site migration (staff).

     Restarts the workflow of a STALLED migration (active, no running workflow, its source login still
    held); its per-item progress makes it carry on rather than copy again, and the answer is checked
    against Temporal before it is reported. A running, finished or failed migration is refused with 409:
    a failed one's source login was deleted when it ended, so only the customer can start it again (or
    staff move it as a free managed migration). Audited (`site.migration.resumed`). Requires staff
    `tickets.manage`.

    Args:
        job_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminResumeSiteMigrationResponse202 | Error]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminResumeSiteMigrationResponse202 | Error | None:
    """Resume a stalled site migration (staff).

     Restarts the workflow of a STALLED migration (active, no running workflow, its source login still
    held); its per-item progress makes it carry on rather than copy again, and the answer is checked
    against Temporal before it is reported. A running, finished or failed migration is refused with 409:
    a failed one's source login was deleted when it ended, so only the customer can start it again (or
    staff move it as a free managed migration). Audited (`site.migration.resumed`). Requires staff
    `tickets.manage`.

    Args:
        job_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminResumeSiteMigrationResponse202 | Error
    """

    return sync_detailed(
        job_id=job_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminResumeSiteMigrationResponse202 | Error]:
    """Resume a stalled site migration (staff).

     Restarts the workflow of a STALLED migration (active, no running workflow, its source login still
    held); its per-item progress makes it carry on rather than copy again, and the answer is checked
    against Temporal before it is reported. A running, finished or failed migration is refused with 409:
    a failed one's source login was deleted when it ended, so only the customer can start it again (or
    staff move it as a free managed migration). Audited (`site.migration.resumed`). Requires staff
    `tickets.manage`.

    Args:
        job_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminResumeSiteMigrationResponse202 | Error]
    """

    kwargs = _get_kwargs(
        job_id=job_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    job_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminResumeSiteMigrationResponse202 | Error | None:
    """Resume a stalled site migration (staff).

     Restarts the workflow of a STALLED migration (active, no running workflow, its source login still
    held); its per-item progress makes it carry on rather than copy again, and the answer is checked
    against Temporal before it is reported. A running, finished or failed migration is refused with 409:
    a failed one's source login was deleted when it ended, so only the customer can start it again (or
    staff move it as a free managed migration). Audited (`site.migration.resumed`). Requires staff
    `tickets.manage`.

    Args:
        job_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminResumeSiteMigrationResponse202 | Error
    """

    return (
        await asyncio_detailed(
            job_id=job_id,
            client=client,
        )
    ).parsed
