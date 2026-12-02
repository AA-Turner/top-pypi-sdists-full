from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_blueprint import SiteBlueprint
from ...models.site_blueprint_update import SiteBlueprintUpdate
from ...types import Response


def _get_kwargs(
    site_blueprint_id: UUID,
    *,
    body: SiteBlueprintUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/site-blueprints/{site_blueprint_id}".format(
            site_blueprint_id=quote(str(site_blueprint_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteBlueprint | None:
    if response.status_code == 200:
        response_200 = SiteBlueprint.from_dict(response.json())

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
) -> Response[Error | SiteBlueprint]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintUpdate,
) -> Response[Error | SiteBlueprint]:
    """Rename a blueprint, or edit its notes.

     Both fields are optional and **omitted is not the same as empty**: omitting `notes` leaves the
    existing note alone, sending `""` clears it. Collapsing the two would make it impossible to clear a
    note, or would wipe one on every rename. Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBlueprintUpdate): ⛔ Omitted is not the same as empty. Omitting a field leaves it
            alone; sending `""` for `notes` clears it. Collapsing the two would make it impossible to
            clear a note, or would wipe one on every rename.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprint]
    """

    kwargs = _get_kwargs(
        site_blueprint_id=site_blueprint_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintUpdate,
) -> Error | SiteBlueprint | None:
    """Rename a blueprint, or edit its notes.

     Both fields are optional and **omitted is not the same as empty**: omitting `notes` leaves the
    existing note alone, sending `""` clears it. Collapsing the two would make it impossible to clear a
    note, or would wipe one on every rename. Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBlueprintUpdate): ⛔ Omitted is not the same as empty. Omitting a field leaves it
            alone; sending `""` for `notes` clears it. Collapsing the two would make it impossible to
            clear a note, or would wipe one on every rename.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprint
    """

    return sync_detailed(
        site_blueprint_id=site_blueprint_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintUpdate,
) -> Response[Error | SiteBlueprint]:
    """Rename a blueprint, or edit its notes.

     Both fields are optional and **omitted is not the same as empty**: omitting `notes` leaves the
    existing note alone, sending `""` clears it. Collapsing the two would make it impossible to clear a
    note, or would wipe one on every rename. Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBlueprintUpdate): ⛔ Omitted is not the same as empty. Omitting a field leaves it
            alone; sending `""` for `notes` clears it. Collapsing the two would make it impossible to
            clear a note, or would wipe one on every rename.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBlueprint]
    """

    kwargs = _get_kwargs(
        site_blueprint_id=site_blueprint_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBlueprintUpdate,
) -> Error | SiteBlueprint | None:
    """Rename a blueprint, or edit its notes.

     Both fields are optional and **omitted is not the same as empty**: omitting `notes` leaves the
    existing note alone, sending `""` clears it. Collapsing the two would make it impossible to clear a
    note, or would wipe one on every rename. Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBlueprintUpdate): ⛔ Omitted is not the same as empty. Omitting a field leaves it
            alone; sending `""` for `notes` clears it. Collapsing the two would make it impossible to
            clear a note, or would wipe one on every rename.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBlueprint
    """

    return (
        await asyncio_detailed(
            site_blueprint_id=site_blueprint_id,
            client=client,
            body=body,
        )
    ).parsed
