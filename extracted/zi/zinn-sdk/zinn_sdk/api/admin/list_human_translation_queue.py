from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.human_queue_page import HumanQueuePage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["locale"] = locale

    params["surface"] = surface

    params["object_ref"] = object_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/i18n/human-queue",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | HumanQueuePage | None:
    if response.status_code == 200:
        response_200 = HumanQueuePage.from_dict(response.json())

        return response_200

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
) -> Response[Error | HumanQueuePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Response[Error | HumanQueuePage]:
    """Strings every AI vendor refused, waiting for a person (staff).

     The bottom rung of the escalation ladder, and the one that makes the ladder terminate. Owner ruling
    2026-08-24: *"if these translations are rejected we need to hand translate them then surely"*.

    A row reaches this queue only after **every** vendor in the cascade — Gemini, then xAI Grok, then
    OpenAI, then Anthropic Claude — has declined it. It carries `status: needs_human`, which is
    deliberately **not** in the pipeline's `NEEDS_WORK` set, so nothing retries it and it stops costing
    money. Six such rows were once measured at ~298 provider calls in three hours for zero translations.

    Each entry carries `draft_text`: the best machine answer seen, for a person to edit rather than
    compose. It is a **draft and is never served** — `text` remains empty until a human submits one
    through `submitHumanTranslation`.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HumanQueuePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        object_ref=object_ref,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Error | HumanQueuePage | None:
    """Strings every AI vendor refused, waiting for a person (staff).

     The bottom rung of the escalation ladder, and the one that makes the ladder terminate. Owner ruling
    2026-08-24: *"if these translations are rejected we need to hand translate them then surely"*.

    A row reaches this queue only after **every** vendor in the cascade — Gemini, then xAI Grok, then
    OpenAI, then Anthropic Claude — has declined it. It carries `status: needs_human`, which is
    deliberately **not** in the pipeline's `NEEDS_WORK` set, so nothing retries it and it stops costing
    money. Six such rows were once measured at ~298 provider calls in three hours for zero translations.

    Each entry carries `draft_text`: the best machine answer seen, for a person to edit rather than
    compose. It is a **draft and is never served** — `text` remains empty until a human submits one
    through `submitHumanTranslation`.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HumanQueuePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        object_ref=object_ref,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Response[Error | HumanQueuePage]:
    """Strings every AI vendor refused, waiting for a person (staff).

     The bottom rung of the escalation ladder, and the one that makes the ladder terminate. Owner ruling
    2026-08-24: *"if these translations are rejected we need to hand translate them then surely"*.

    A row reaches this queue only after **every** vendor in the cascade — Gemini, then xAI Grok, then
    OpenAI, then Anthropic Claude — has declined it. It carries `status: needs_human`, which is
    deliberately **not** in the pipeline's `NEEDS_WORK` set, so nothing retries it and it stops costing
    money. Six such rows were once measured at ~298 provider calls in three hours for zero translations.

    Each entry carries `draft_text`: the best machine answer seen, for a person to edit rather than
    compose. It is a **draft and is never served** — `text` remains empty until a human submits one
    through `submitHumanTranslation`.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HumanQueuePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        locale=locale,
        surface=surface,
        object_ref=object_ref,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    locale: str | Unset = UNSET,
    surface: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
) -> Error | HumanQueuePage | None:
    """Strings every AI vendor refused, waiting for a person (staff).

     The bottom rung of the escalation ladder, and the one that makes the ladder terminate. Owner ruling
    2026-08-24: *"if these translations are rejected we need to hand translate them then surely"*.

    A row reaches this queue only after **every** vendor in the cascade — Gemini, then xAI Grok, then
    OpenAI, then Anthropic Claude — has declined it. It carries `status: needs_human`, which is
    deliberately **not** in the pipeline's `NEEDS_WORK` set, so nothing retries it and it stops costing
    money. Six such rows were once measured at ~298 provider calls in three hours for zero translations.

    Each entry carries `draft_text`: the best machine answer seen, for a person to edit rather than
    compose. It is a **draft and is never served** — `text` remains empty until a human submits one
    through `submitHumanTranslation`.

    Requires staff + `translations.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        locale (str | Unset):
        surface (str | Unset):
        object_ref (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HumanQueuePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            locale=locale,
            surface=surface,
            object_ref=object_ref,
        )
    ).parsed
