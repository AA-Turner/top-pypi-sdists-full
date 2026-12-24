from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.heal_container_body import HealContainerBody
from ...models.heal_container_response_202 import HealContainerResponse202
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: HealContainerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/heal".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HealContainerResponse202 | None:
    if response.status_code == 202:
        response_202 = HealContainerResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HealContainerResponse202]:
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
    body: HealContainerBody,
) -> Response[Error | HealContainerResponse202]:
    """Roll back to the last live release, or restart the current one.

     Gated on `hosting.deploy.manage` (MCP `container_app_heal`). Never edits code or settings; the
    deploy gates apply (`402 NOT_PAID`, held for abuse). `409 NOTHING_TO_ROLL_BACK` when no earlier
    release went live.

    Args:
        app_id (UUID):
        body (HealContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HealContainerResponse202]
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
    body: HealContainerBody,
) -> Error | HealContainerResponse202 | None:
    """Roll back to the last live release, or restart the current one.

     Gated on `hosting.deploy.manage` (MCP `container_app_heal`). Never edits code or settings; the
    deploy gates apply (`402 NOT_PAID`, held for abuse). `409 NOTHING_TO_ROLL_BACK` when no earlier
    release went live.

    Args:
        app_id (UUID):
        body (HealContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HealContainerResponse202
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
    body: HealContainerBody,
) -> Response[Error | HealContainerResponse202]:
    """Roll back to the last live release, or restart the current one.

     Gated on `hosting.deploy.manage` (MCP `container_app_heal`). Never edits code or settings; the
    deploy gates apply (`402 NOT_PAID`, held for abuse). `409 NOTHING_TO_ROLL_BACK` when no earlier
    release went live.

    Args:
        app_id (UUID):
        body (HealContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HealContainerResponse202]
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
    body: HealContainerBody,
) -> Error | HealContainerResponse202 | None:
    """Roll back to the last live release, or restart the current one.

     Gated on `hosting.deploy.manage` (MCP `container_app_heal`). Never edits code or settings; the
    deploy gates apply (`402 NOT_PAID`, held for abuse). `409 NOTHING_TO_ROLL_BACK` when no earlier
    release went live.

    Args:
        app_id (UUID):
        body (HealContainerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HealContainerResponse202
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
