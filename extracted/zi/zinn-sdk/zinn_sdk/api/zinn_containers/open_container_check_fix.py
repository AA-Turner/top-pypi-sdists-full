from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.open_container_check_fix_body import OpenContainerCheckFixBody
from ...models.open_container_check_fix_response_200 import OpenContainerCheckFixResponse200
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: OpenContainerCheckFixBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/checks/fix".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OpenContainerCheckFixResponse200 | None:
    if response.status_code == 200:
        response_200 = OpenContainerCheckFixResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OpenContainerCheckFixResponse200]:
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
    body: OpenContainerCheckFixBody,
) -> Response[Error | OpenContainerCheckFixResponse200]:
    """Write one package bump from the code checks to a new fix branch.

     Gated on `hosting.deploy.manage`, audited. For a GitHub repository with an exact `name==version` pin
    in `requirements.txt`, writes the bump to a NEW branch `zinn-fix/<package>-<version>` cut from the
    branch the app deploys and returns GitHub's compare page, where the customer opens the pull request.
    The deploy branch is never written. Anything else (lockfile ecosystems, no pin, no GitHub access)
    answers `manual` with the command that makes the change.

    Args:
        app_id (UUID):
        body (OpenContainerCheckFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenContainerCheckFixResponse200]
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
    body: OpenContainerCheckFixBody,
) -> Error | OpenContainerCheckFixResponse200 | None:
    """Write one package bump from the code checks to a new fix branch.

     Gated on `hosting.deploy.manage`, audited. For a GitHub repository with an exact `name==version` pin
    in `requirements.txt`, writes the bump to a NEW branch `zinn-fix/<package>-<version>` cut from the
    branch the app deploys and returns GitHub's compare page, where the customer opens the pull request.
    The deploy branch is never written. Anything else (lockfile ecosystems, no pin, no GitHub access)
    answers `manual` with the command that makes the change.

    Args:
        app_id (UUID):
        body (OpenContainerCheckFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenContainerCheckFixResponse200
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
    body: OpenContainerCheckFixBody,
) -> Response[Error | OpenContainerCheckFixResponse200]:
    """Write one package bump from the code checks to a new fix branch.

     Gated on `hosting.deploy.manage`, audited. For a GitHub repository with an exact `name==version` pin
    in `requirements.txt`, writes the bump to a NEW branch `zinn-fix/<package>-<version>` cut from the
    branch the app deploys and returns GitHub's compare page, where the customer opens the pull request.
    The deploy branch is never written. Anything else (lockfile ecosystems, no pin, no GitHub access)
    answers `manual` with the command that makes the change.

    Args:
        app_id (UUID):
        body (OpenContainerCheckFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenContainerCheckFixResponse200]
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
    body: OpenContainerCheckFixBody,
) -> Error | OpenContainerCheckFixResponse200 | None:
    """Write one package bump from the code checks to a new fix branch.

     Gated on `hosting.deploy.manage`, audited. For a GitHub repository with an exact `name==version` pin
    in `requirements.txt`, writes the bump to a NEW branch `zinn-fix/<package>-<version>` cut from the
    branch the app deploys and returns GitHub's compare page, where the customer opens the pull request.
    The deploy branch is never written. Anything else (lockfile ecosystems, no pin, no GitHub access)
    answers `manual` with the command that makes the change.

    Args:
        app_id (UUID):
        body (OpenContainerCheckFixBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenContainerCheckFixResponse200
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
