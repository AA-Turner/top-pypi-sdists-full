from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_recipe_run_list import AiRecipeRunList
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    recipe_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/recipes/{recipe_id}/runs".format(
            recipe_id=quote(str(recipe_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiRecipeRunList | Error | None:
    if response.status_code == 200:
        response_200 = AiRecipeRunList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiRecipeRunList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    recipe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiRecipeRunList | Error]:
    """What an AI posting recipe has produced.

     Newest first. ⭐ The screen that answers *"is my schedule actually running?"* — the question a silent
    stop makes unanswerable. A recipe with a cadence, an empty list here and a `next_run_at` in the past
    is a state a customer can act on. Requires `links.view`.

    Args:
        recipe_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiRecipeRunList | Error]
    """

    kwargs = _get_kwargs(
        recipe_id=recipe_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    recipe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiRecipeRunList | Error | None:
    """What an AI posting recipe has produced.

     Newest first. ⭐ The screen that answers *"is my schedule actually running?"* — the question a silent
    stop makes unanswerable. A recipe with a cadence, an empty list here and a `next_run_at` in the past
    is a state a customer can act on. Requires `links.view`.

    Args:
        recipe_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiRecipeRunList | Error
    """

    return sync_detailed(
        recipe_id=recipe_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    recipe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiRecipeRunList | Error]:
    """What an AI posting recipe has produced.

     Newest first. ⭐ The screen that answers *"is my schedule actually running?"* — the question a silent
    stop makes unanswerable. A recipe with a cadence, an empty list here and a `next_run_at` in the past
    is a state a customer can act on. Requires `links.view`.

    Args:
        recipe_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiRecipeRunList | Error]
    """

    kwargs = _get_kwargs(
        recipe_id=recipe_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    recipe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AiRecipeRunList | Error | None:
    """What an AI posting recipe has produced.

     Newest first. ⭐ The screen that answers *"is my schedule actually running?"* — the question a silent
    stop makes unanswerable. A recipe with a cadence, an empty list here and a `next_run_at` in the past
    is a state a customer can act on. Requires `links.view`.

    Args:
        recipe_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiRecipeRunList | Error
    """

    return (
        await asyncio_detailed(
            recipe_id=recipe_id,
            client=client,
        )
    ).parsed
