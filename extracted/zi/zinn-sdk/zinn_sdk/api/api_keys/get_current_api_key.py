from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.current_api_key import CurrentApiKey
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/api-keys/current",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CurrentApiKey | Error | None:
    if response.status_code == 200:
        response_200 = CurrentApiKey.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CurrentApiKey | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CurrentApiKey | Error]:
    """Describe the API key making this call.

     Returns the **calling** key's own metadata and permissions (`scopes`) and the organization it
    belongs to — never the secret or its hash. A billing-panel module's "Test connection" compares
    `scopes` with the permissions it needs and names the ones missing before a paid order fails on one
    (P7-212).

    Requires only a valid API key: **no permission key**, because a key granted nothing must still be
    able to learn that it was granted nothing, and what it reads is only its own grant. There is no id
    to pass, so it cannot read another key or another organization. A missing, unknown or revoked key is
    a 401. A signed-in person has no key on the request, so the answer is a 404. Throttled like every
    other key read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CurrentApiKey | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> CurrentApiKey | Error | None:
    """Describe the API key making this call.

     Returns the **calling** key's own metadata and permissions (`scopes`) and the organization it
    belongs to — never the secret or its hash. A billing-panel module's "Test connection" compares
    `scopes` with the permissions it needs and names the ones missing before a paid order fails on one
    (P7-212).

    Requires only a valid API key: **no permission key**, because a key granted nothing must still be
    able to learn that it was granted nothing, and what it reads is only its own grant. There is no id
    to pass, so it cannot read another key or another organization. A missing, unknown or revoked key is
    a 401. A signed-in person has no key on the request, so the answer is a 404. Throttled like every
    other key read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CurrentApiKey | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CurrentApiKey | Error]:
    """Describe the API key making this call.

     Returns the **calling** key's own metadata and permissions (`scopes`) and the organization it
    belongs to — never the secret or its hash. A billing-panel module's "Test connection" compares
    `scopes` with the permissions it needs and names the ones missing before a paid order fails on one
    (P7-212).

    Requires only a valid API key: **no permission key**, because a key granted nothing must still be
    able to learn that it was granted nothing, and what it reads is only its own grant. There is no id
    to pass, so it cannot read another key or another organization. A missing, unknown or revoked key is
    a 401. A signed-in person has no key on the request, so the answer is a 404. Throttled like every
    other key read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CurrentApiKey | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> CurrentApiKey | Error | None:
    """Describe the API key making this call.

     Returns the **calling** key's own metadata and permissions (`scopes`) and the organization it
    belongs to — never the secret or its hash. A billing-panel module's "Test connection" compares
    `scopes` with the permissions it needs and names the ones missing before a paid order fails on one
    (P7-212).

    Requires only a valid API key: **no permission key**, because a key granted nothing must still be
    able to learn that it was granted nothing, and what it reads is only its own grant. There is no id
    to pass, so it cannot read another key or another organization. A missing, unknown or revoked key is
    a 401. A signed-in person has no key on the request, so the answer is a 404. Throttled like every
    other key read.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CurrentApiKey | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
