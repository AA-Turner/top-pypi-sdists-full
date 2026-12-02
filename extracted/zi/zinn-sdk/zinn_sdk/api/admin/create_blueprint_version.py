from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.blueprint import Blueprint
from ...models.blueprint_version_create import BlueprintVersionCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    blueprint_id: UUID,
    *,
    body: BlueprintVersionCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/blueprints/{blueprint_id}/versions".format(
            blueprint_id=quote(str(blueprint_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Blueprint | Error | None:
    if response.status_code == 201:
        response_201 = Blueprint.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Blueprint | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BlueprintVersionCreate,
) -> Response[Blueprint | Error]:
    """Edit a blueprint — as a new version (staff).

     ⛔ **A published blueprint is immutable and stays so** (#1959 asks to keep that). An "edit" publishes
    the **next version** carrying the supplied spec, so every site already built keeps a truthful
    pointer to exactly what it was made from.

    The new version is a **draft**: publishing is a second, deliberate act, so a half-finished edit
    cannot start building customer sites the moment it is saved.

    `spec.plugins.must_use` entries are validated as plain wp.org slugs. A rejected slug is a `422`
    rather than a silent drop — the driver filters unsafe names, and an operator who saved a typo would
    otherwise never learn the plugin will not install. Requires staff + `fleet.manage`.

    Args:
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BlueprintVersionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Blueprint | Error]
    """

    kwargs = _get_kwargs(
        blueprint_id=blueprint_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BlueprintVersionCreate,
) -> Blueprint | Error | None:
    """Edit a blueprint — as a new version (staff).

     ⛔ **A published blueprint is immutable and stays so** (#1959 asks to keep that). An "edit" publishes
    the **next version** carrying the supplied spec, so every site already built keeps a truthful
    pointer to exactly what it was made from.

    The new version is a **draft**: publishing is a second, deliberate act, so a half-finished edit
    cannot start building customer sites the moment it is saved.

    `spec.plugins.must_use` entries are validated as plain wp.org slugs. A rejected slug is a `422`
    rather than a silent drop — the driver filters unsafe names, and an operator who saved a typo would
    otherwise never learn the plugin will not install. Requires staff + `fleet.manage`.

    Args:
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BlueprintVersionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Blueprint | Error
    """

    return sync_detailed(
        blueprint_id=blueprint_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BlueprintVersionCreate,
) -> Response[Blueprint | Error]:
    """Edit a blueprint — as a new version (staff).

     ⛔ **A published blueprint is immutable and stays so** (#1959 asks to keep that). An "edit" publishes
    the **next version** carrying the supplied spec, so every site already built keeps a truthful
    pointer to exactly what it was made from.

    The new version is a **draft**: publishing is a second, deliberate act, so a half-finished edit
    cannot start building customer sites the moment it is saved.

    `spec.plugins.must_use` entries are validated as plain wp.org slugs. A rejected slug is a `422`
    rather than a silent drop — the driver filters unsafe names, and an operator who saved a typo would
    otherwise never learn the plugin will not install. Requires staff + `fleet.manage`.

    Args:
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BlueprintVersionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Blueprint | Error]
    """

    kwargs = _get_kwargs(
        blueprint_id=blueprint_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BlueprintVersionCreate,
) -> Blueprint | Error | None:
    """Edit a blueprint — as a new version (staff).

     ⛔ **A published blueprint is immutable and stays so** (#1959 asks to keep that). An "edit" publishes
    the **next version** carrying the supplied spec, so every site already built keeps a truthful
    pointer to exactly what it was made from.

    The new version is a **draft**: publishing is a second, deliberate act, so a half-finished edit
    cannot start building customer sites the moment it is saved.

    `spec.plugins.must_use` entries are validated as plain wp.org slugs. A rejected slug is a `422`
    rather than a silent drop — the driver filters unsafe names, and an operator who saved a typo would
    otherwise never learn the plugin will not install. Requires staff + `fleet.manage`.

    Args:
        blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (BlueprintVersionCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Blueprint | Error
    """

    return (
        await asyncio_detailed(
            blueprint_id=blueprint_id,
            client=client,
            body=body,
        )
    ).parsed
