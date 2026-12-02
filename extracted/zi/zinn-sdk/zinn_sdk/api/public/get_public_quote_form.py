from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_form_config import QuoteFormConfig
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/quotes/form",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | QuoteFormConfig | None:
    if response.status_code == 200:
        response_200 = QuoteFormConfig.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | QuoteFormConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | QuoteFormConfig]:
    """What the free-quote form needs to render itself.

     **Anonymous** — no credential, no tenant. Reports the Cloudflare Turnstile **site key** (public by
    construction; it ships in the page's HTML) and the enum choices the form's dropdowns are built from.

    ⛔ The choices come from here rather than being hand-copied into the client for the reason a hand-
    maintained copy of anything always goes wrong: it goes stale silently and then submits a value the
    engine refuses, which the visitor sees as an error on a field they filled in correctly.

    ⛔ `turnstile_site_key` is `null` — never `""` — when no challenge is configured. The client branches
    on it, and "not configured" and "configured as an empty string" must be distinguishable on the wire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteFormConfig]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | QuoteFormConfig | None:
    """What the free-quote form needs to render itself.

     **Anonymous** — no credential, no tenant. Reports the Cloudflare Turnstile **site key** (public by
    construction; it ships in the page's HTML) and the enum choices the form's dropdowns are built from.

    ⛔ The choices come from here rather than being hand-copied into the client for the reason a hand-
    maintained copy of anything always goes wrong: it goes stale silently and then submits a value the
    engine refuses, which the visitor sees as an error on a field they filled in correctly.

    ⛔ `turnstile_site_key` is `null` — never `""` — when no challenge is configured. The client branches
    on it, and "not configured" and "configured as an empty string" must be distinguishable on the wire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteFormConfig
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | QuoteFormConfig]:
    """What the free-quote form needs to render itself.

     **Anonymous** — no credential, no tenant. Reports the Cloudflare Turnstile **site key** (public by
    construction; it ships in the page's HTML) and the enum choices the form's dropdowns are built from.

    ⛔ The choices come from here rather than being hand-copied into the client for the reason a hand-
    maintained copy of anything always goes wrong: it goes stale silently and then submits a value the
    engine refuses, which the visitor sees as an error on a field they filled in correctly.

    ⛔ `turnstile_site_key` is `null` — never `""` — when no challenge is configured. The client branches
    on it, and "not configured" and "configured as an empty string" must be distinguishable on the wire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteFormConfig]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | QuoteFormConfig | None:
    """What the free-quote form needs to render itself.

     **Anonymous** — no credential, no tenant. Reports the Cloudflare Turnstile **site key** (public by
    construction; it ships in the page's HTML) and the enum choices the form's dropdowns are built from.

    ⛔ The choices come from here rather than being hand-copied into the client for the reason a hand-
    maintained copy of anything always goes wrong: it goes stale silently and then submits a value the
    engine refuses, which the visitor sees as an error on a field they filled in correctly.

    ⛔ `turnstile_site_key` is `null` — never `""` — when no challenge is configured. The client branches
    on it, and "not configured" and "configured as an empty string" must be distinguishable on the wire.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteFormConfig
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
