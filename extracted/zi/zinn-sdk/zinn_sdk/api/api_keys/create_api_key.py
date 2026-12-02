from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.api_key_create import ApiKeyCreate
from ...models.api_key_created import ApiKeyCreated
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ApiKeyCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/api-keys",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ApiKeyCreated | Error | None:
    if response.status_code == 201:
        response_201 = ApiKeyCreated.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[ApiKeyCreated | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ApiKeyCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ApiKeyCreated | Error]:
    """Create an API key.

     Mints a new per-org API key and returns the full `zdk_…` token **once** — only its hash is stored,
    so a lost token is replaced, never recovered. The requested `scopes` must be permissions the caller
    already holds in the target org; asking for one you do not hold is a `403` (a key can never out-
    scope its creator). Send an `Idempotency-Key` so a retry after a lost response returns the same
    token rather than orphaning a key. Requires `apikeys.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (ApiKeyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiKeyCreated | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ApiKeyCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> ApiKeyCreated | Error | None:
    """Create an API key.

     Mints a new per-org API key and returns the full `zdk_…` token **once** — only its hash is stored,
    so a lost token is replaced, never recovered. The requested `scopes` must be permissions the caller
    already holds in the target org; asking for one you do not hold is a `403` (a key can never out-
    scope its creator). Send an `Idempotency-Key` so a retry after a lost response returns the same
    token rather than orphaning a key. Requires `apikeys.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (ApiKeyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiKeyCreated | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ApiKeyCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ApiKeyCreated | Error]:
    """Create an API key.

     Mints a new per-org API key and returns the full `zdk_…` token **once** — only its hash is stored,
    so a lost token is replaced, never recovered. The requested `scopes` must be permissions the caller
    already holds in the target org; asking for one you do not hold is a `403` (a key can never out-
    scope its creator). Send an `Idempotency-Key` so a retry after a lost response returns the same
    token rather than orphaning a key. Requires `apikeys.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (ApiKeyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApiKeyCreated | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ApiKeyCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> ApiKeyCreated | Error | None:
    """Create an API key.

     Mints a new per-org API key and returns the full `zdk_…` token **once** — only its hash is stored,
    so a lost token is replaced, never recovered. The requested `scopes` must be permissions the caller
    already holds in the target org; asking for one you do not hold is a `403` (a key can never out-
    scope its creator). Send an `Idempotency-Key` so a retry after a lost response returns the same
    token rather than orphaning a key. Requires `apikeys.manage`.

    Args:
        idempotency_key (UUID | Unset):
        body (ApiKeyCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApiKeyCreated | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
