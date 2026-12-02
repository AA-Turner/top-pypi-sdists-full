from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_import import SiteImport
from ...models.site_import_create import SiteImportCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SiteImportCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-imports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteImport | None:
    if response.status_code == 202:
        response_202 = SiteImport.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteImport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteImportCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteImport]:
    """Restore a site from a web archive, or migrate one in.

     Starts a durable, resumable import workflow and returns the new job state, never a bare
    acknowledgement. A Wayback restore **must** name `snapshot_day`: the most recent capture of an
    expired domain is usually a parking page, so there is no safe default (422 without it). The output
    is either a static HTML document root or a WordPress import — both are supported and neither is a
    default. A site with an import already running returns 409. ⚠️ `ownership_attested` is recorded, not
    enforced: the platform's obligation here is to know who requested what. Requires
    `hosting.import.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteImport]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SiteImportCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteImport | None:
    """Restore a site from a web archive, or migrate one in.

     Starts a durable, resumable import workflow and returns the new job state, never a bare
    acknowledgement. A Wayback restore **must** name `snapshot_day`: the most recent capture of an
    expired domain is usually a parking page, so there is no safe default (422 without it). The output
    is either a static HTML document root or a WordPress import — both are supported and neither is a
    default. A site with an import already running returns 409. ⚠️ `ownership_attested` is recorded, not
    enforced: the platform's obligation here is to know who requested what. Requires
    `hosting.import.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteImport
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteImportCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | SiteImport]:
    """Restore a site from a web archive, or migrate one in.

     Starts a durable, resumable import workflow and returns the new job state, never a bare
    acknowledgement. A Wayback restore **must** name `snapshot_day`: the most recent capture of an
    expired domain is usually a parking page, so there is no safe default (422 without it). The output
    is either a static HTML document root or a WordPress import — both are supported and neither is a
    default. A site with an import already running returns 409. ⚠️ `ownership_attested` is recorded, not
    enforced: the platform's obligation here is to know who requested what. Requires
    `hosting.import.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteImport]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteImportCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | SiteImport | None:
    """Restore a site from a web archive, or migrate one in.

     Starts a durable, resumable import workflow and returns the new job state, never a bare
    acknowledgement. A Wayback restore **must** name `snapshot_day`: the most recent capture of an
    expired domain is usually a parking page, so there is no safe default (422 without it). The output
    is either a static HTML document root or a WordPress import — both are supported and neither is a
    default. A site with an import already running returns 409. ⚠️ `ownership_attested` is recorded, not
    enforced: the platform's obligation here is to know who requested what. Requires
    `hosting.import.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (SiteImportCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteImport
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
