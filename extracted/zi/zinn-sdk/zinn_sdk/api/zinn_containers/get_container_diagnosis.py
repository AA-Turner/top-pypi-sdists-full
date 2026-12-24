from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_diagnosis import ContainerDiagnosis
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/diagnosis".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerDiagnosis | Error | None:
    if response.status_code == 200:
        response_200 = ContainerDiagnosis.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerDiagnosis | Error]:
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
) -> Response[ContainerDiagnosis | Error]:
    """Why the app's newest build or run failed, and the steps to fix it.

     Gated on `sites.view`. Self-healing deploys (MCP `container_app_diagnose`): `stage` is `build` (the
    newest build failed), `runtime` (the app crashed or failed) or `none`. `cause` is a code
    (`secrets_found`, `no_dockerfile`, `missing_env`, `wrong_port`, ...) or empty when we cannot name it
    (never a guess); `fix` lists ordered steps an AI coder applies (`edit_code`, `set_env`,
    `set_setting`, `rotate_key`, `redeploy`, `read_evidence`); `heal` lists what `POST .../heal` can do.
    Reads the cluster only for an app that is down.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerDiagnosis | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerDiagnosis | Error | None:
    """Why the app's newest build or run failed, and the steps to fix it.

     Gated on `sites.view`. Self-healing deploys (MCP `container_app_diagnose`): `stage` is `build` (the
    newest build failed), `runtime` (the app crashed or failed) or `none`. `cause` is a code
    (`secrets_found`, `no_dockerfile`, `missing_env`, `wrong_port`, ...) or empty when we cannot name it
    (never a guess); `fix` lists ordered steps an AI coder applies (`edit_code`, `set_env`,
    `set_setting`, `rotate_key`, `redeploy`, `read_evidence`); `heal` lists what `POST .../heal` can do.
    Reads the cluster only for an app that is down.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerDiagnosis | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerDiagnosis | Error]:
    """Why the app's newest build or run failed, and the steps to fix it.

     Gated on `sites.view`. Self-healing deploys (MCP `container_app_diagnose`): `stage` is `build` (the
    newest build failed), `runtime` (the app crashed or failed) or `none`. `cause` is a code
    (`secrets_found`, `no_dockerfile`, `missing_env`, `wrong_port`, ...) or empty when we cannot name it
    (never a guess); `fix` lists ordered steps an AI coder applies (`edit_code`, `set_env`,
    `set_setting`, `rotate_key`, `redeploy`, `read_evidence`); `heal` lists what `POST .../heal` can do.
    Reads the cluster only for an app that is down.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerDiagnosis | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ContainerDiagnosis | Error | None:
    """Why the app's newest build or run failed, and the steps to fix it.

     Gated on `sites.view`. Self-healing deploys (MCP `container_app_diagnose`): `stage` is `build` (the
    newest build failed), `runtime` (the app crashed or failed) or `none`. `cause` is a code
    (`secrets_found`, `no_dockerfile`, `missing_env`, `wrong_port`, ...) or empty when we cannot name it
    (never a guess); `fix` lists ordered steps an AI coder applies (`edit_code`, `set_env`,
    `set_setting`, `rotate_key`, `redeploy`, `read_evidence`); `heal` lists what `POST .../heal` can do.
    Reads the cluster only for an app that is down.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerDiagnosis | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
