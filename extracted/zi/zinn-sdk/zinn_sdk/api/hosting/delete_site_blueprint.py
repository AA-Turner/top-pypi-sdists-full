from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_blueprint_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/site-blueprints/{site_blueprint_id}".format(
            site_blueprint_id=quote(str(site_blueprint_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Delete a site blueprint.

     Removes the template and its screenshot. ⛔ **The backup is not deleted** — it is one of the
    customer's restore points and always was; the blueprint only held it open past the org's ordinary
    retention, and deleting the blueprint releases that pin. A blueprint that sites have been built from
    is refused with a `422`: the deployment rows are the record of what a live site was made from.
    Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_blueprint_id=site_blueprint_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete a site blueprint.

     Removes the template and its screenshot. ⛔ **The backup is not deleted** — it is one of the
    customer's restore points and always was; the blueprint only held it open past the org's ordinary
    retention, and deleting the blueprint releases that pin. A blueprint that sites have been built from
    is refused with a `422`: the deployment rows are the record of what a live site was made from.
    Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        site_blueprint_id=site_blueprint_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Delete a site blueprint.

     Removes the template and its screenshot. ⛔ **The backup is not deleted** — it is one of the
    customer's restore points and always was; the blueprint only held it open past the org's ordinary
    retention, and deleting the blueprint releases that pin. A blueprint that sites have been built from
    is refused with a `422`: the deployment rows are the record of what a live site was made from.
    Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        site_blueprint_id=site_blueprint_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_blueprint_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Delete a site blueprint.

     Removes the template and its screenshot. ⛔ **The backup is not deleted** — it is one of the
    customer's restore points and always was; the blueprint only held it open past the org's ordinary
    retention, and deleting the blueprint releases that pin. A blueprint that sites have been built from
    is refused with a `422`: the deployment rows are the record of what a live site was made from.
    Requires `sites.blueprint.manage`.

    Args:
        site_blueprint_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            site_blueprint_id=site_blueprint_id,
            client=client,
        )
    ).parsed
