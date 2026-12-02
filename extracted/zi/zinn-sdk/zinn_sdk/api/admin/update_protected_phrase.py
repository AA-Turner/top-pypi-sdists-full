from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.protected_phrase import ProtectedPhrase
from ...models.protected_phrase_write import ProtectedPhraseWrite
from ...types import Response


def _get_kwargs(
    phrase_id: UUID,
    *,
    body: ProtectedPhraseWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/i18n/glossary/phrases/{phrase_id}".format(
            phrase_id=quote(str(phrase_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProtectedPhrase | None:
    if response.status_code == 200:
        response_200 = ProtectedPhrase.from_dict(response.json())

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
) -> Response[Error | ProtectedPhrase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    phrase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Response[Error | ProtectedPhrase]:
    """Change a recorded product-name decision (staff, audit-logged).

     Only the fields sent are changed. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        phrase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedPhrase]
    """

    kwargs = _get_kwargs(
        phrase_id=phrase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    phrase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Error | ProtectedPhrase | None:
    """Change a recorded product-name decision (staff, audit-logged).

     Only the fields sent are changed. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        phrase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedPhrase
    """

    return sync_detailed(
        phrase_id=phrase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    phrase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Response[Error | ProtectedPhrase]:
    """Change a recorded product-name decision (staff, audit-logged).

     Only the fields sent are changed. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        phrase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedPhrase]
    """

    kwargs = _get_kwargs(
        phrase_id=phrase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    phrase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Error | ProtectedPhrase | None:
    """Change a recorded product-name decision (staff, audit-logged).

     Only the fields sent are changed. Requires staff + `translations.glossary.manage`; audit-logged.

    Args:
        phrase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedPhrase
    """

    return (
        await asyncio_detailed(
            phrase_id=phrase_id,
            client=client,
            body=body,
        )
    ).parsed
