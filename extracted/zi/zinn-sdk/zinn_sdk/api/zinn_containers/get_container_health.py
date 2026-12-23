from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_health import ContainerHealth
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/health".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ContainerHealth | Error | None:
    if response.status_code == 200:
        response_200 = ContainerHealth.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerHealth | Error]:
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
) -> Response[ContainerHealth | Error]:
    """The health report of a container app (security, code and runtime errors).

     Gated on `sites.view`. The last stored security scan of the app's live address: missing security
    headers, files that must never be public (`.env`, `.git`, database dumps, `phpinfo`) judged by what
    the response BODY contains (a single-page app that answers 200 everywhere is not flagged), insecure
    session cookies, wildcard CORS with credentials, version banners and directory listings. A scan runs
    on its own when a release turns live and on `POST`. `security.scanned=false` means no scan exists
    yet, and `security.reached=false` means the app could not be reached: neither is ever "clean". Image
    CVEs are `GET /v1/containers/{app_id}/vulnerabilities`. `code` reads the build log of the build that
    made the live release for type errors, lint errors and warnings, build warnings and deprecated
    packages (`source=image`: the live release was a ready-made image, nothing of ours to read;
    `source=none`: nothing built or live yet; `building=true`: the first build is still running).
    `runtime` is what the same scan read from the app's own output (live run and last crashed run:
    uncaught exceptions, error log lines, restarts) and our edge's 5xx answers of the last 24 h;
    `reached=false` is never clean.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerHealth | Error]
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
) -> ContainerHealth | Error | None:
    """The health report of a container app (security, code and runtime errors).

     Gated on `sites.view`. The last stored security scan of the app's live address: missing security
    headers, files that must never be public (`.env`, `.git`, database dumps, `phpinfo`) judged by what
    the response BODY contains (a single-page app that answers 200 everywhere is not flagged), insecure
    session cookies, wildcard CORS with credentials, version banners and directory listings. A scan runs
    on its own when a release turns live and on `POST`. `security.scanned=false` means no scan exists
    yet, and `security.reached=false` means the app could not be reached: neither is ever "clean". Image
    CVEs are `GET /v1/containers/{app_id}/vulnerabilities`. `code` reads the build log of the build that
    made the live release for type errors, lint errors and warnings, build warnings and deprecated
    packages (`source=image`: the live release was a ready-made image, nothing of ours to read;
    `source=none`: nothing built or live yet; `building=true`: the first build is still running).
    `runtime` is what the same scan read from the app's own output (live run and last crashed run:
    uncaught exceptions, error log lines, restarts) and our edge's 5xx answers of the last 24 h;
    `reached=false` is never clean.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerHealth | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ContainerHealth | Error]:
    """The health report of a container app (security, code and runtime errors).

     Gated on `sites.view`. The last stored security scan of the app's live address: missing security
    headers, files that must never be public (`.env`, `.git`, database dumps, `phpinfo`) judged by what
    the response BODY contains (a single-page app that answers 200 everywhere is not flagged), insecure
    session cookies, wildcard CORS with credentials, version banners and directory listings. A scan runs
    on its own when a release turns live and on `POST`. `security.scanned=false` means no scan exists
    yet, and `security.reached=false` means the app could not be reached: neither is ever "clean". Image
    CVEs are `GET /v1/containers/{app_id}/vulnerabilities`. `code` reads the build log of the build that
    made the live release for type errors, lint errors and warnings, build warnings and deprecated
    packages (`source=image`: the live release was a ready-made image, nothing of ours to read;
    `source=none`: nothing built or live yet; `building=true`: the first build is still running).
    `runtime` is what the same scan read from the app's own output (live run and last crashed run:
    uncaught exceptions, error log lines, restarts) and our edge's 5xx answers of the last 24 h;
    `reached=false` is never clean.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerHealth | Error]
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
) -> ContainerHealth | Error | None:
    """The health report of a container app (security, code and runtime errors).

     Gated on `sites.view`. The last stored security scan of the app's live address: missing security
    headers, files that must never be public (`.env`, `.git`, database dumps, `phpinfo`) judged by what
    the response BODY contains (a single-page app that answers 200 everywhere is not flagged), insecure
    session cookies, wildcard CORS with credentials, version banners and directory listings. A scan runs
    on its own when a release turns live and on `POST`. `security.scanned=false` means no scan exists
    yet, and `security.reached=false` means the app could not be reached: neither is ever "clean". Image
    CVEs are `GET /v1/containers/{app_id}/vulnerabilities`. `code` reads the build log of the build that
    made the live release for type errors, lint errors and warnings, build warnings and deprecated
    packages (`source=image`: the live release was a ready-made image, nothing of ours to read;
    `source=none`: nothing built or live yet; `building=true`: the first build is still running).
    `runtime` is what the same scan read from the app's own output (live run and last crashed run:
    uncaught exceptions, error log lines, restarts) and our edge's 5xx answers of the last 24 h;
    `reached=false` is never clean.

    Args:
        app_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerHealth | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
        )
    ).parsed
