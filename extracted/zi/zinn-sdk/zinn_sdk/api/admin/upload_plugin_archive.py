from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_package import PluginPackage
from ...models.upload_plugin_archive_body import UploadPluginArchiveBody
from ...types import Response


def _get_kwargs(
    package_id: UUID,
    *,
    body: UploadPluginArchiveBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-packages/{package_id}/zip".format(
            package_id=quote(str(package_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PluginPackage | None:
    if response.status_code == 200:
        response_200 = PluginPackage.from_dict(response.json())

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
) -> Response[Error | PluginPackage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    package_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadPluginArchiveBody,
) -> Response[Error | PluginPackage]:
    """Upload a plugin ZIP (staff).

     ⛔ The bytes go **through the engine**, never a presigned PUT: a plugin archive is arbitrary PHP we
    will execute on customer boxes, so a rejected upload must leave nothing in the bucket. Refused if it
    is empty, larger than 64 MB, or does not begin with the ZIP magic. Replacing an archive writes a
    **new key** and deletes the old one, so a bad upload cannot destroy the archive sites are still
    being built from. Requires staff + `fleet.manage`.

    Args:
        package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadPluginArchiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginPackage]
    """

    kwargs = _get_kwargs(
        package_id=package_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    package_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadPluginArchiveBody,
) -> Error | PluginPackage | None:
    """Upload a plugin ZIP (staff).

     ⛔ The bytes go **through the engine**, never a presigned PUT: a plugin archive is arbitrary PHP we
    will execute on customer boxes, so a rejected upload must leave nothing in the bucket. Refused if it
    is empty, larger than 64 MB, or does not begin with the ZIP magic. Replacing an archive writes a
    **new key** and deletes the old one, so a bad upload cannot destroy the archive sites are still
    being built from. Requires staff + `fleet.manage`.

    Args:
        package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadPluginArchiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginPackage
    """

    return sync_detailed(
        package_id=package_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    package_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadPluginArchiveBody,
) -> Response[Error | PluginPackage]:
    """Upload a plugin ZIP (staff).

     ⛔ The bytes go **through the engine**, never a presigned PUT: a plugin archive is arbitrary PHP we
    will execute on customer boxes, so a rejected upload must leave nothing in the bucket. Refused if it
    is empty, larger than 64 MB, or does not begin with the ZIP magic. Replacing an archive writes a
    **new key** and deletes the old one, so a bad upload cannot destroy the archive sites are still
    being built from. Requires staff + `fleet.manage`.

    Args:
        package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadPluginArchiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginPackage]
    """

    kwargs = _get_kwargs(
        package_id=package_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    package_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadPluginArchiveBody,
) -> Error | PluginPackage | None:
    """Upload a plugin ZIP (staff).

     ⛔ The bytes go **through the engine**, never a presigned PUT: a plugin archive is arbitrary PHP we
    will execute on customer boxes, so a rejected upload must leave nothing in the bucket. Refused if it
    is empty, larger than 64 MB, or does not begin with the ZIP magic. Replacing an archive writes a
    **new key** and deletes the old one, so a bad upload cannot destroy the archive sites are still
    being built from. Requires staff + `fleet.manage`.

    Args:
        package_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadPluginArchiveBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginPackage
    """

    return (
        await asyncio_detailed(
            package_id=package_id,
            client=client,
            body=body,
        )
    ).parsed
