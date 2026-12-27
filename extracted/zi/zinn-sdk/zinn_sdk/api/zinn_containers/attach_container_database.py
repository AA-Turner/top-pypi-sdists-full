from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.attach_container_database_body import AttachContainerDatabaseBody
from ...models.attach_container_database_response_200 import AttachContainerDatabaseResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    app_id: UUID,
    *,
    body: AttachContainerDatabaseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/containers/{app_id}/databases".format(
            app_id=quote(str(app_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AttachContainerDatabaseResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AttachContainerDatabaseResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AttachContainerDatabaseResponse200 | Error]:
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
    body: AttachContainerDatabaseBody,
) -> Response[AttachContainerDatabaseResponse200 | Error]:
    """Attach a managed database to the app (`zinnector apps db add`).

     PostgreSQL, MySQL or Redis. Gated on `hosting.deploy.manage` (the app), `databases.manage` (its
    allow-list) and `databases.credentials.reveal` (the password moves into the app); app and database
    must be in the SAME organisation. In one call, on the server: every public address Zinn® Deploy apps
    connect from is added to the database's allow-list (rules described "Zinn® Deploy apps (added by
    apps db add)", kept current when app nodes change; they admit the app pool, so the password and TLS
    stay the boundary); the connection string (it asks for a verified server certificate) is stored as a
    write-only secret named `env_name`; and the platform root CA is mounted into the app, with
    `ZINN_DATABASE_CA_FILE`, `NODE_EXTRA_CA_CERTS` (unless the app sets its own) and, for PostgreSQL,
    `PGSSLROOTCERT` naming it. The password never crosses this API. The app gets one new release.
    Nothing is written when the call is refused. Audit-logged as `container.database_attached` (no
    secret). A name the app already uses is refused with `ENV_NAME_TAKEN`: choose another `env_name`, or
    send `replace_existing: true`. A replaced secret is kept in the app, unread, and is used again when
    the database is detached.

    Args:
        app_id (UUID):
        body (AttachContainerDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AttachContainerDatabaseResponse200 | Error]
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
    body: AttachContainerDatabaseBody,
) -> AttachContainerDatabaseResponse200 | Error | None:
    """Attach a managed database to the app (`zinnector apps db add`).

     PostgreSQL, MySQL or Redis. Gated on `hosting.deploy.manage` (the app), `databases.manage` (its
    allow-list) and `databases.credentials.reveal` (the password moves into the app); app and database
    must be in the SAME organisation. In one call, on the server: every public address Zinn® Deploy apps
    connect from is added to the database's allow-list (rules described "Zinn® Deploy apps (added by
    apps db add)", kept current when app nodes change; they admit the app pool, so the password and TLS
    stay the boundary); the connection string (it asks for a verified server certificate) is stored as a
    write-only secret named `env_name`; and the platform root CA is mounted into the app, with
    `ZINN_DATABASE_CA_FILE`, `NODE_EXTRA_CA_CERTS` (unless the app sets its own) and, for PostgreSQL,
    `PGSSLROOTCERT` naming it. The password never crosses this API. The app gets one new release.
    Nothing is written when the call is refused. Audit-logged as `container.database_attached` (no
    secret). A name the app already uses is refused with `ENV_NAME_TAKEN`: choose another `env_name`, or
    send `replace_existing: true`. A replaced secret is kept in the app, unread, and is used again when
    the database is detached.

    Args:
        app_id (UUID):
        body (AttachContainerDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AttachContainerDatabaseResponse200 | Error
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
    body: AttachContainerDatabaseBody,
) -> Response[AttachContainerDatabaseResponse200 | Error]:
    """Attach a managed database to the app (`zinnector apps db add`).

     PostgreSQL, MySQL or Redis. Gated on `hosting.deploy.manage` (the app), `databases.manage` (its
    allow-list) and `databases.credentials.reveal` (the password moves into the app); app and database
    must be in the SAME organisation. In one call, on the server: every public address Zinn® Deploy apps
    connect from is added to the database's allow-list (rules described "Zinn® Deploy apps (added by
    apps db add)", kept current when app nodes change; they admit the app pool, so the password and TLS
    stay the boundary); the connection string (it asks for a verified server certificate) is stored as a
    write-only secret named `env_name`; and the platform root CA is mounted into the app, with
    `ZINN_DATABASE_CA_FILE`, `NODE_EXTRA_CA_CERTS` (unless the app sets its own) and, for PostgreSQL,
    `PGSSLROOTCERT` naming it. The password never crosses this API. The app gets one new release.
    Nothing is written when the call is refused. Audit-logged as `container.database_attached` (no
    secret). A name the app already uses is refused with `ENV_NAME_TAKEN`: choose another `env_name`, or
    send `replace_existing: true`. A replaced secret is kept in the app, unread, and is used again when
    the database is detached.

    Args:
        app_id (UUID):
        body (AttachContainerDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AttachContainerDatabaseResponse200 | Error]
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
    body: AttachContainerDatabaseBody,
) -> AttachContainerDatabaseResponse200 | Error | None:
    """Attach a managed database to the app (`zinnector apps db add`).

     PostgreSQL, MySQL or Redis. Gated on `hosting.deploy.manage` (the app), `databases.manage` (its
    allow-list) and `databases.credentials.reveal` (the password moves into the app); app and database
    must be in the SAME organisation. In one call, on the server: every public address Zinn® Deploy apps
    connect from is added to the database's allow-list (rules described "Zinn® Deploy apps (added by
    apps db add)", kept current when app nodes change; they admit the app pool, so the password and TLS
    stay the boundary); the connection string (it asks for a verified server certificate) is stored as a
    write-only secret named `env_name`; and the platform root CA is mounted into the app, with
    `ZINN_DATABASE_CA_FILE`, `NODE_EXTRA_CA_CERTS` (unless the app sets its own) and, for PostgreSQL,
    `PGSSLROOTCERT` naming it. The password never crosses this API. The app gets one new release.
    Nothing is written when the call is refused. Audit-logged as `container.database_attached` (no
    secret). A name the app already uses is refused with `ENV_NAME_TAKEN`: choose another `env_name`, or
    send `replace_existing: true`. A replaced secret is kept in the app, unread, and is used again when
    the database is detached.

    Args:
        app_id (UUID):
        body (AttachContainerDatabaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AttachContainerDatabaseResponse200 | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            body=body,
        )
    ).parsed
