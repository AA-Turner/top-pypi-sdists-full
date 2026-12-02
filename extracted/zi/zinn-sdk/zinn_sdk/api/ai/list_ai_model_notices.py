from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_model_notice_list import AiModelNoticeList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/model-notices",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiModelNoticeList | Error | None:
    if response.status_code == 200:
        response_200 = AiModelNoticeList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AiModelNoticeList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiModelNoticeList | Error]:
    """Saved AI model choices that were moved to the newest model.

     When a provider releases a newer model and the oldest of its family retires, every recipe or board
    that had saved the retiring model is moved to the newest model of the same family, and one notice is
    left here so the customer knows what changed and why. Undismissed notices only, newest first, at
    most 50. Requires `links.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelNoticeList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AiModelNoticeList | Error | None:
    """Saved AI model choices that were moved to the newest model.

     When a provider releases a newer model and the oldest of its family retires, every recipe or board
    that had saved the retiring model is moved to the newest model of the same family, and one notice is
    left here so the customer knows what changed and why. Undismissed notices only, newest first, at
    most 50. Requires `links.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelNoticeList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AiModelNoticeList | Error]:
    """Saved AI model choices that were moved to the newest model.

     When a provider releases a newer model and the oldest of its family retires, every recipe or board
    that had saved the retiring model is moved to the newest model of the same family, and one notice is
    left here so the customer knows what changed and why. Undismissed notices only, newest first, at
    most 50. Requires `links.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiModelNoticeList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AiModelNoticeList | Error | None:
    """Saved AI model choices that were moved to the newest model.

     When a provider releases a newer model and the oldest of its family retires, every recipe or board
    that had saved the retiring model is moved to the newest model of the same family, and one notice is
    left here so the customer knows what changed and why. Undismissed notices only, newest first, at
    most 50. Requires `links.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiModelNoticeList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
