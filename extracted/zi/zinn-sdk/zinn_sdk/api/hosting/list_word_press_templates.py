from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_word_press_templates_response_200 import ListWordPressTemplatesResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wordpress/templates",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListWordPressTemplatesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListWordPressTemplatesResponse200.from_dict(response.json())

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
) -> Response[Error | ListWordPressTemplatesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListWordPressTemplatesResponse200]:
    """List the WordPress templates a customer may apply.

     The published `Blueprint` versions for the product lines the caller actually has WordPress sites on.
    ⛔ The **existing** blueprint, not a second "template" concept: a platform with two answers to *"what
    is this site made of"* has neither.

    Drafts are excluded — an unpublished blueprint's spec is still editable, so offering one would let
    the thing the customer applied change afterwards. Each row carries the plugin slugs the template
    declares, so a customer can see what applying it will put on their site **before** they apply it.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListWordPressTemplatesResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListWordPressTemplatesResponse200 | None:
    """List the WordPress templates a customer may apply.

     The published `Blueprint` versions for the product lines the caller actually has WordPress sites on.
    ⛔ The **existing** blueprint, not a second "template" concept: a platform with two answers to *"what
    is this site made of"* has neither.

    Drafts are excluded — an unpublished blueprint's spec is still editable, so offering one would let
    the thing the customer applied change afterwards. Each row carries the plugin slugs the template
    declares, so a customer can see what applying it will put on their site **before** they apply it.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListWordPressTemplatesResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListWordPressTemplatesResponse200]:
    """List the WordPress templates a customer may apply.

     The published `Blueprint` versions for the product lines the caller actually has WordPress sites on.
    ⛔ The **existing** blueprint, not a second "template" concept: a platform with two answers to *"what
    is this site made of"* has neither.

    Drafts are excluded — an unpublished blueprint's spec is still editable, so offering one would let
    the thing the customer applied change afterwards. Each row carries the plugin slugs the template
    declares, so a customer can see what applying it will put on their site **before** they apply it.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListWordPressTemplatesResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListWordPressTemplatesResponse200 | None:
    """List the WordPress templates a customer may apply.

     The published `Blueprint` versions for the product lines the caller actually has WordPress sites on.
    ⛔ The **existing** blueprint, not a second "template" concept: a platform with two answers to *"what
    is this site made of"* has neither.

    Drafts are excluded — an unpublished blueprint's spec is still editable, so offering one would let
    the thing the customer applied change afterwards. Each row carries the plugin slugs the template
    declares, so a customer can see what applying it will put on their site **before** they apply it.
    Requires `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListWordPressTemplatesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
