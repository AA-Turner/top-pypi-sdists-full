from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.protected_term import ProtectedTerm
from ...models.protected_term_write import ProtectedTermWrite
from ...types import Response


def _get_kwargs(
    term_id: UUID,
    *,
    body: ProtectedTermWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/i18n/glossary/{term_id}".format(
            term_id=quote(str(term_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ProtectedTerm | None:
    if response.status_code == 200:
        response_200 = ProtectedTerm.from_dict(response.json())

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
) -> Response[Error | ProtectedTerm]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    term_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Response[Error | ProtectedTerm]:
    """Change a glossary term (staff, audit-logged).

     Only the fields sent are changed — so `{"enabled": false}` retires a term without touching its note.
    Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        term_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedTerm]
    """

    kwargs = _get_kwargs(
        term_id=term_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    term_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Error | ProtectedTerm | None:
    """Change a glossary term (staff, audit-logged).

     Only the fields sent are changed — so `{"enabled": false}` retires a term without touching its note.
    Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        term_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedTerm
    """

    return sync_detailed(
        term_id=term_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    term_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Response[Error | ProtectedTerm]:
    """Change a glossary term (staff, audit-logged).

     Only the fields sent are changed — so `{"enabled": false}` retires a term without touching its note.
    Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        term_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedTerm]
    """

    kwargs = _get_kwargs(
        term_id=term_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    term_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Error | ProtectedTerm | None:
    """Change a glossary term (staff, audit-logged).

     Only the fields sent are changed — so `{"enabled": false}` retires a term without touching its note.
    Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        term_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedTerm
    """

    return (
        await asyncio_detailed(
            term_id=term_id,
            client=client,
            body=body,
        )
    ).parsed
