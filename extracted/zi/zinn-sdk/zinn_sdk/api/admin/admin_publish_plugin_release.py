from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_plugin_release import AdminPluginRelease
from ...models.error import Error
from ...models.plugin_release_publish import PluginReleasePublish
from ...models.plugin_release_publish_upload import PluginReleasePublishUpload
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PluginReleasePublish | PluginReleasePublishUpload | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugins/releases",
    }

    if isinstance(body, PluginReleasePublish):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, PluginReleasePublishUpload):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPluginRelease | Error | None:
    if response.status_code == 200:
        response_200 = AdminPluginRelease.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdminPluginRelease.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPluginRelease | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginReleasePublish | PluginReleasePublishUpload | Unset = UNSET,
) -> Response[AdminPluginRelease | Error]:
    """Publish a plugin release (staff).

     Uploads an installable plugin zip and records it as a release. Requires staff `wpplugins.publish` —
    a supply-chain authority: what lands here is executable PHP that WordPress installs on sites we do
    not own.

    The publisher **states** `package_sha256` and the upload is refused unless the bytes match it.
    Computing the digest here instead would make the field decorative: it would prove only that we can
    hash what we received.

    ⛔ `make_current` defaults to `false`. Publishing an artefact and pointing every installed site at it
    are two decisions, and collapsing them means uploading a build is the act of shipping it to the
    whole estate.

    ⭐ Send the zip as `multipart/form-data` (`package` part) — the release publisher does (Q146). A file
    part is streamed to a temporary file as it arrives, never counted against the 32 MB JSON body cap,
    and accepted up to **128 MB**; one byte over is refused `413` while it streams. The JSON form
    (`package_base64`) is kept for small artefacts and is bounded by that 32 MB body cap — about 24 MB
    of zip — and a larger JSON body is refused `413` with a sentence naming the multipart door, rather
    than the connection being dropped.

    Args:
        body (PluginReleasePublish):
        body (PluginReleasePublishUpload): The same release as `PluginReleasePublish`, with the
            zip as a FILE part rather than base64 (Q146). This is the door with no practical ceiling:
            the part is streamed to a temporary file and never counted against the JSON body cap.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginRelease | Error]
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
    body: PluginReleasePublish | PluginReleasePublishUpload | Unset = UNSET,
) -> AdminPluginRelease | Error | None:
    """Publish a plugin release (staff).

     Uploads an installable plugin zip and records it as a release. Requires staff `wpplugins.publish` —
    a supply-chain authority: what lands here is executable PHP that WordPress installs on sites we do
    not own.

    The publisher **states** `package_sha256` and the upload is refused unless the bytes match it.
    Computing the digest here instead would make the field decorative: it would prove only that we can
    hash what we received.

    ⛔ `make_current` defaults to `false`. Publishing an artefact and pointing every installed site at it
    are two decisions, and collapsing them means uploading a build is the act of shipping it to the
    whole estate.

    ⭐ Send the zip as `multipart/form-data` (`package` part) — the release publisher does (Q146). A file
    part is streamed to a temporary file as it arrives, never counted against the 32 MB JSON body cap,
    and accepted up to **128 MB**; one byte over is refused `413` while it streams. The JSON form
    (`package_base64`) is kept for small artefacts and is bounded by that 32 MB body cap — about 24 MB
    of zip — and a larger JSON body is refused `413` with a sentence naming the multipart door, rather
    than the connection being dropped.

    Args:
        body (PluginReleasePublish):
        body (PluginReleasePublishUpload): The same release as `PluginReleasePublish`, with the
            zip as a FILE part rather than base64 (Q146). This is the door with no practical ceiling:
            the part is streamed to a temporary file and never counted against the JSON body cap.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginRelease | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginReleasePublish | PluginReleasePublishUpload | Unset = UNSET,
) -> Response[AdminPluginRelease | Error]:
    """Publish a plugin release (staff).

     Uploads an installable plugin zip and records it as a release. Requires staff `wpplugins.publish` —
    a supply-chain authority: what lands here is executable PHP that WordPress installs on sites we do
    not own.

    The publisher **states** `package_sha256` and the upload is refused unless the bytes match it.
    Computing the digest here instead would make the field decorative: it would prove only that we can
    hash what we received.

    ⛔ `make_current` defaults to `false`. Publishing an artefact and pointing every installed site at it
    are two decisions, and collapsing them means uploading a build is the act of shipping it to the
    whole estate.

    ⭐ Send the zip as `multipart/form-data` (`package` part) — the release publisher does (Q146). A file
    part is streamed to a temporary file as it arrives, never counted against the 32 MB JSON body cap,
    and accepted up to **128 MB**; one byte over is refused `413` while it streams. The JSON form
    (`package_base64`) is kept for small artefacts and is bounded by that 32 MB body cap — about 24 MB
    of zip — and a larger JSON body is refused `413` with a sentence naming the multipart door, rather
    than the connection being dropped.

    Args:
        body (PluginReleasePublish):
        body (PluginReleasePublishUpload): The same release as `PluginReleasePublish`, with the
            zip as a FILE part rather than base64 (Q146). This is the door with no practical ceiling:
            the part is streamed to a temporary file and never counted against the JSON body cap.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginRelease | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PluginReleasePublish | PluginReleasePublishUpload | Unset = UNSET,
) -> AdminPluginRelease | Error | None:
    """Publish a plugin release (staff).

     Uploads an installable plugin zip and records it as a release. Requires staff `wpplugins.publish` —
    a supply-chain authority: what lands here is executable PHP that WordPress installs on sites we do
    not own.

    The publisher **states** `package_sha256` and the upload is refused unless the bytes match it.
    Computing the digest here instead would make the field decorative: it would prove only that we can
    hash what we received.

    ⛔ `make_current` defaults to `false`. Publishing an artefact and pointing every installed site at it
    are two decisions, and collapsing them means uploading a build is the act of shipping it to the
    whole estate.

    ⭐ Send the zip as `multipart/form-data` (`package` part) — the release publisher does (Q146). A file
    part is streamed to a temporary file as it arrives, never counted against the 32 MB JSON body cap,
    and accepted up to **128 MB**; one byte over is refused `413` while it streams. The JSON form
    (`package_base64`) is kept for small artefacts and is bounded by that 32 MB body cap — about 24 MB
    of zip — and a larger JSON body is refused `413` with a sentence naming the multipart door, rather
    than the connection being dropped.

    Args:
        body (PluginReleasePublish):
        body (PluginReleasePublishUpload): The same release as `PluginReleasePublish`, with the
            zip as a FILE part rather than base64 (Q146). This is the door with no practical ceiling:
            the part is streamed to a temporary file and never counted against the JSON body cap.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginRelease | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
