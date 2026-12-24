from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.put_container_file_content_body import PutContainerFileContentBody
from ...models.put_container_file_content_response_200 import PutContainerFileContentResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: PutContainerFileContentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/containers/{app_id}/files/content".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PutContainerFileContentResponse200 | None:
    if response.status_code == 200:
        response_200 = PutContainerFileContentResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PutContainerFileContentResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutContainerFileContentBody,
) -> Response[Error | PutContainerFileContentResponse200]:
    """Save, create or upload one file in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Written with the app's own user, so the file belongs to
    the app. `create: true` refuses to overwrite (409 `FILES_EXISTS`). Outside `/data` the file resets
    to the image's copy at the next deploy (`persistent`). Audit-logged with the path and size, never
    the content.

    Args:
        app_id (UUID):
        body (PutContainerFileContentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PutContainerFileContentResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutContainerFileContentBody,
) -> Error | PutContainerFileContentResponse200 | None:
    """Save, create or upload one file in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Written with the app's own user, so the file belongs to
    the app. `create: true` refuses to overwrite (409 `FILES_EXISTS`). Outside `/data` the file resets
    to the image's copy at the next deploy (`persistent`). Audit-logged with the path and size, never
    the content.

    Args:
        app_id (UUID):
        body (PutContainerFileContentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PutContainerFileContentResponse200
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutContainerFileContentBody,
) -> Response[Error | PutContainerFileContentResponse200]:
    """Save, create or upload one file in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Written with the app's own user, so the file belongs to
    the app. `create: true` refuses to overwrite (409 `FILES_EXISTS`). Outside `/data` the file resets
    to the image's copy at the next deploy (`persistent`). Audit-logged with the path and size, never
    the content.

    Args:
        app_id (UUID):
        body (PutContainerFileContentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PutContainerFileContentResponse200]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutContainerFileContentBody,
) -> Error | PutContainerFileContentResponse200 | None:
    """Save, create or upload one file in a running app.

     Gated on `hosting.deploy.manage` (ZDQ-03 a). Written with the app's own user, so the file belongs to
    the app. `create: true` refuses to overwrite (409 `FILES_EXISTS`). Outside `/data` the file resets
    to the image's copy at the next deploy (`persistent`). Audit-logged with the path and size, never
    the content.

    Args:
        app_id (UUID):
        body (PutContainerFileContentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PutContainerFileContentResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
