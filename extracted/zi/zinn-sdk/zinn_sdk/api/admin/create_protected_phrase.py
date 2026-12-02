from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.protected_phrase import ProtectedPhrase
from ...models.protected_phrase_write import ProtectedPhraseWrite
from ...types import Response


def _get_kwargs(
    *,
    body: ProtectedPhraseWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/i18n/glossary/phrases",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProtectedPhrase | None:
    if response.status_code == 201:
        response_201 = ProtectedPhrase.from_dict(response.json())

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
) -> Response[Error | ProtectedPhrase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Response[Error | ProtectedPhrase]:
    """Record a decision about a product name (staff, audit-logged).

     `rationale` is required and has a minimum length, and that is the feature rather than form hygiene:
    a decision recorded without its reasoning is the absence it replaces. Two `422`s guard shapes that
    cannot be enforced — `mark_plus_prose` with no mark promises a mark it does not name, and
    `mark_plus_prose` whose mark is the whole phrase demands the name survive untranslated *and* that
    its prose be translated, which no answer can satisfy. Requires staff +
    `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedPhrase]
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
    body: ProtectedPhraseWrite,
) -> Error | ProtectedPhrase | None:
    """Record a decision about a product name (staff, audit-logged).

     `rationale` is required and has a minimum length, and that is the feature rather than form hygiene:
    a decision recorded without its reasoning is the absence it replaces. Two `422`s guard shapes that
    cannot be enforced — `mark_plus_prose` with no mark promises a mark it does not name, and
    `mark_plus_prose` whose mark is the whole phrase demands the name survive untranslated *and* that
    its prose be translated, which no answer can satisfy. Requires staff +
    `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProtectedPhrase
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Response[Error | ProtectedPhrase]:
    """Record a decision about a product name (staff, audit-logged).

     `rationale` is required and has a minimum length, and that is the feature rather than form hygiene:
    a decision recorded without its reasoning is the absence it replaces. Two `422`s guard shapes that
    cannot be enforced — `mark_plus_prose` with no mark promises a mark it does not name, and
    `mark_plus_prose` whose mark is the whole phrase demands the name survive untranslated *and* that
    its prose be translated, which no answer can satisfy. Requires staff +
    `translations.glossary.manage`; audit-logged.

    Args:
        body (ProtectedPhraseWrite): Create or update body. On `POST`, `phrase` and `rationale`
            are required. On `PATCH` every field is optional and only the ones sent are changed.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProtectedPhrase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProtectedPhraseWrite,
) -> Error | ProtectedPhrase | None:
    """Record a decision about a product name (staff, audit-logged).

     `rationale` is required and has a minimum length, and that is the feature rather than form hygiene:
    a decision recorded without its reasoning is the absence it replaces. Two `422`s guard shapes that
    cannot be enforced — `mark_plus_prose` with no mark promises a mark it does not name, and
    `mark_plus_prose` whose mark is the whole phrase demands the name survive untranslated *and* that
    its prose be translated, which no answer can satisfy. Requires staff +
    `translations.glossary.manage`; audit-logged.

    Args:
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
            client=client,
            body=body,
        )
    ).parsed
