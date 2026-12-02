from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.protected_term import ProtectedTerm
from ...models.protected_term_write import ProtectedTermWrite
from ...types import Response


def _get_kwargs(
    *,
    body: ProtectedTermWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/i18n/glossary",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ProtectedTerm | None:
    if response.status_code == 201:
        response_201 = ProtectedTerm.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Response[Error | ProtectedTerm]:
    """Add a term to the glossary (staff, audit-logged).

     Adds one term. Terms are unique within the glossary **regardless of case**, so adding `slack` next
    to `Slack` is a `422` pointing at the existing entry rather than a second row nobody can tell apart.
    Takes effect on the next translation — already-translated locales are not re-translated by this
    call; use `POST /v1/admin/translations/retranslate` or `manage.py translate_pending --status failed`
    for that. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedTerm]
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
    body: ProtectedTermWrite,
) -> Error | ProtectedTerm | None:
    """Add a term to the glossary (staff, audit-logged).

     Adds one term. Terms are unique within the glossary **regardless of case**, so adding `slack` next
    to `Slack` is a `422` pointing at the existing entry rather than a second row nobody can tell apart.
    Takes effect on the next translation — already-translated locales are not re-translated by this
    call; use `POST /v1/admin/translations/retranslate` or `manage.py translate_pending --status failed`
    for that. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedTerm
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Response[Error | ProtectedTerm]:
    """Add a term to the glossary (staff, audit-logged).

     Adds one term. Terms are unique within the glossary **regardless of case**, so adding `slack` next
    to `Slack` is a `422` pointing at the existing entry rather than a second row nobody can tell apart.
    Takes effect on the next translation — already-translated locales are not re-translated by this
    call; use `POST /v1/admin/translations/retranslate` or `manage.py translate_pending --status failed`
    for that. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedTermWrite): Create or update body. On `POST`, `term` is required and the
            others default. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedTerm]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedTermWrite,
) -> Error | ProtectedTerm | None:
    """Add a term to the glossary (staff, audit-logged).

     Adds one term. Terms are unique within the glossary **regardless of case**, so adding `slack` next
    to `Slack` is a `422` pointing at the existing entry rather than a second row nobody can tell apart.
    Takes effect on the next translation — already-translated locales are not re-translated by this
    call; use `POST /v1/admin/translations/retranslate` or `manage.py translate_pending --status failed`
    for that. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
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
            client=client,
            body=body,
        )
    ).parsed
