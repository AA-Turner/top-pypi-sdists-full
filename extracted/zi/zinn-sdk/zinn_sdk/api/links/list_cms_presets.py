from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_cms_presets_response_200 import ListCmsPresetsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/target-presets",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListCmsPresetsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCmsPresetsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListCmsPresetsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListCmsPresetsResponse200]:
    """The headless CMS products we can publish to, and what each can carry.

     The catalogue the set-up screen offers — Payload, Strapi, Directus, Ghost, Shopify, Webflow and a
    custom endpoint — each with the capabilities that product actually supports and a hint telling the
    customer where to find their key. Gated on `links.view`.

    ⛔ The capability sets genuinely differ and are not decoration. Ghost is the only one with a first-
    class canonical-url field; Webflow claims almost nothing because a Webflow collection's fields are
    whatever the designer made them, and sending a field that does not exist is a validation error the
    customer cannot act on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCmsPresetsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListCmsPresetsResponse200 | None:
    """The headless CMS products we can publish to, and what each can carry.

     The catalogue the set-up screen offers — Payload, Strapi, Directus, Ghost, Shopify, Webflow and a
    custom endpoint — each with the capabilities that product actually supports and a hint telling the
    customer where to find their key. Gated on `links.view`.

    ⛔ The capability sets genuinely differ and are not decoration. Ghost is the only one with a first-
    class canonical-url field; Webflow claims almost nothing because a Webflow collection's fields are
    whatever the designer made them, and sending a field that does not exist is a validation error the
    customer cannot act on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCmsPresetsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListCmsPresetsResponse200]:
    """The headless CMS products we can publish to, and what each can carry.

     The catalogue the set-up screen offers — Payload, Strapi, Directus, Ghost, Shopify, Webflow and a
    custom endpoint — each with the capabilities that product actually supports and a hint telling the
    customer where to find their key. Gated on `links.view`.

    ⛔ The capability sets genuinely differ and are not decoration. Ghost is the only one with a first-
    class canonical-url field; Webflow claims almost nothing because a Webflow collection's fields are
    whatever the designer made them, and sending a field that does not exist is a validation error the
    customer cannot act on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCmsPresetsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListCmsPresetsResponse200 | None:
    """The headless CMS products we can publish to, and what each can carry.

     The catalogue the set-up screen offers — Payload, Strapi, Directus, Ghost, Shopify, Webflow and a
    custom endpoint — each with the capabilities that product actually supports and a hint telling the
    customer where to find their key. Gated on `links.view`.

    ⛔ The capability sets genuinely differ and are not decoration. Ghost is the only one with a first-
    class canonical-url field; Webflow claims almost nothing because a Webflow collection's fields are
    whatever the designer made them, and sending a field that does not exist is a validation error the
    customer cannot act on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCmsPresetsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
