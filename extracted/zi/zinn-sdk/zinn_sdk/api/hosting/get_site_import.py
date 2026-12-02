from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_import import SiteImport
from ...types import Response


def _get_kwargs(
    import_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-imports/{import_id}".format(
            import_id=quote(str(import_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteImport | None:
    if response.status_code == 200:
        response_200 = SiteImport.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteImport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteImport]:
    """One import job's state and progress.

     A pure database read — everything reported comes from rows the workflow writes, so polling costs no
    archive call. Progress is per-URL counters rather than only a percentage, because "which step" is
    the useful answer when a customer asks why a restore is slow. `budget_exhausted` is surfaced
    deliberately: a job that stopped because it ran out of requests otherwise looks exactly like one
    that finished. Requires `sites.view`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteImport]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteImport | None:
    """One import job's state and progress.

     A pure database read — everything reported comes from rows the workflow writes, so polling costs no
    archive call. Progress is per-URL counters rather than only a percentage, because "which step" is
    the useful answer when a customer asks why a restore is slow. `budget_exhausted` is surfaced
    deliberately: a job that stopped because it ran out of requests otherwise looks exactly like one
    that finished. Requires `sites.view`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteImport
    """

    return sync_detailed(
        import_id=import_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteImport]:
    """One import job's state and progress.

     A pure database read — everything reported comes from rows the workflow writes, so polling costs no
    archive call. Progress is per-URL counters rather than only a percentage, because "which step" is
    the useful answer when a customer asks why a restore is slow. `budget_exhausted` is surfaced
    deliberately: a job that stopped because it ran out of requests otherwise looks exactly like one
    that finished. Requires `sites.view`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteImport]
    """

    kwargs = _get_kwargs(
        import_id=import_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteImport | None:
    """One import job's state and progress.

     A pure database read — everything reported comes from rows the workflow writes, so polling costs no
    archive call. Progress is per-URL counters rather than only a percentage, because "which step" is
    the useful answer when a customer asks why a restore is slow. `budget_exhausted` is surfaced
    deliberately: a job that stopped because it ran out of requests otherwise looks exactly like one
    that finished. Requires `sites.view`.

    Args:
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteImport
    """

    return (
        await asyncio_detailed(
            import_id=import_id,
            client=client,
        )
    ).parsed
