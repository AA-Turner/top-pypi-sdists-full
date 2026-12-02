from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.generate_standalone_images import GenerateStandaloneImages
from ...models.standalone_image_result import StandaloneImageResult
from ...types import Response


def _get_kwargs(
    *,
    body: GenerateStandaloneImages,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/images/library",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StandaloneImageResult | None:
    if response.status_code == 201:
        response_201 = StandaloneImageResult.from_dict(response.json())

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
) -> Response[Error | StandaloneImageResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GenerateStandaloneImages,
) -> Response[Error | StandaloneImageResult]:
    """Generate images from a prompt, with no post involved.

     Draws up to four images from the customer's own prompt and keeps them in their library for 90 days.
    Requires `links.edit`.

    ⭐ This is the door that makes image generation a product rather than a post decoration. Every other
    image operation needs a content post to exist first; a hosting customer who wants a hero picture for
    their homepage, a social card or a product shot has none and never will.

    Billing is the **one AI meter** — BYO key first, then Zinn® credits, then whatever the plan
    includes; there is no separate image SKU. ⛔ A suspended account or one with no active subscription
    is refused before anything is drawn (§2.46), with `AI_NOT_IN_GOOD_STANDING` rather than the top-up
    message: that one is fixed by settling the account, and offering a credit button there sends the
    customer to a screen that cannot help them.

    The response carries `unmet` — anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped.

    Args:
        body (GenerateStandaloneImages): One standalone generation request — the customer's own
            words.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StandaloneImageResult]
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
    body: GenerateStandaloneImages,
) -> Error | StandaloneImageResult | None:
    """Generate images from a prompt, with no post involved.

     Draws up to four images from the customer's own prompt and keeps them in their library for 90 days.
    Requires `links.edit`.

    ⭐ This is the door that makes image generation a product rather than a post decoration. Every other
    image operation needs a content post to exist first; a hosting customer who wants a hero picture for
    their homepage, a social card or a product shot has none and never will.

    Billing is the **one AI meter** — BYO key first, then Zinn® credits, then whatever the plan
    includes; there is no separate image SKU. ⛔ A suspended account or one with no active subscription
    is refused before anything is drawn (§2.46), with `AI_NOT_IN_GOOD_STANDING` rather than the top-up
    message: that one is fixed by settling the account, and offering a credit button there sends the
    customer to a screen that cannot help them.

    The response carries `unmet` — anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped.

    Args:
        body (GenerateStandaloneImages): One standalone generation request — the customer's own
            words.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StandaloneImageResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: GenerateStandaloneImages,
) -> Response[Error | StandaloneImageResult]:
    """Generate images from a prompt, with no post involved.

     Draws up to four images from the customer's own prompt and keeps them in their library for 90 days.
    Requires `links.edit`.

    ⭐ This is the door that makes image generation a product rather than a post decoration. Every other
    image operation needs a content post to exist first; a hosting customer who wants a hero picture for
    their homepage, a social card or a product shot has none and never will.

    Billing is the **one AI meter** — BYO key first, then Zinn® credits, then whatever the plan
    includes; there is no separate image SKU. ⛔ A suspended account or one with no active subscription
    is refused before anything is drawn (§2.46), with `AI_NOT_IN_GOOD_STANDING` rather than the top-up
    message: that one is fixed by settling the account, and offering a credit button there sends the
    customer to a screen that cannot help them.

    The response carries `unmet` — anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped.

    Args:
        body (GenerateStandaloneImages): One standalone generation request — the customer's own
            words.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StandaloneImageResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: GenerateStandaloneImages,
) -> Error | StandaloneImageResult | None:
    """Generate images from a prompt, with no post involved.

     Draws up to four images from the customer's own prompt and keeps them in their library for 90 days.
    Requires `links.edit`.

    ⭐ This is the door that makes image generation a product rather than a post decoration. Every other
    image operation needs a content post to exist first; a hosting customer who wants a hero picture for
    their homepage, a social card or a product shot has none and never will.

    Billing is the **one AI meter** — BYO key first, then Zinn® credits, then whatever the plan
    includes; there is no separate image SKU. ⛔ A suspended account or one with no active subscription
    is refused before anything is drawn (§2.46), with `AI_NOT_IN_GOOD_STANDING` rather than the top-up
    message: that one is fixed by settling the account, and offering a credit button there sends the
    customer to a screen that cannot help them.

    The response carries `unmet` — anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped.

    Args:
        body (GenerateStandaloneImages): One standalone generation request — the customer's own
            words.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StandaloneImageResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
