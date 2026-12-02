from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_offer import AdminOffer
from ...models.admin_offer_write import AdminOfferWrite
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminOfferWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/offers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminOffer | Error | None:
    if response.status_code == 201:
        response_201 = AdminOffer.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdminOffer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> Response[AdminOffer | Error]:
    """Add an offer (staff).

     ⚖️ The owner's *"add neew ones too with url to the page or upgrade etc"*. Its copy enters the
    translation pipeline **in this request**, which is what makes his *"they need to translte
    instantly"* true rather than aspirational.

    ⛔ `cta_url` must be an in-app path starting with a single `/` or an absolute `https://` URL. A
    `javascript:` or `data:` scheme is refused, and so is a protocol-relative `//host` — which reads as
    a path to a human reviewing the form and as a different origin to every browser. Requires
    `notices.manage`.

    Args:
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOffer | Error]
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
    body: AdminOfferWrite,
) -> AdminOffer | Error | None:
    """Add an offer (staff).

     ⚖️ The owner's *"add neew ones too with url to the page or upgrade etc"*. Its copy enters the
    translation pipeline **in this request**, which is what makes his *"they need to translte
    instantly"* true rather than aspirational.

    ⛔ `cta_url` must be an in-app path starting with a single `/` or an absolute `https://` URL. A
    `javascript:` or `data:` scheme is refused, and so is a protocol-relative `//host` — which reads as
    a path to a human reviewing the form and as a different origin to every browser. Requires
    `notices.manage`.

    Args:
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOffer | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> Response[AdminOffer | Error]:
    """Add an offer (staff).

     ⚖️ The owner's *"add neew ones too with url to the page or upgrade etc"*. Its copy enters the
    translation pipeline **in this request**, which is what makes his *"they need to translte
    instantly"* true rather than aspirational.

    ⛔ `cta_url` must be an in-app path starting with a single `/` or an absolute `https://` URL. A
    `javascript:` or `data:` scheme is refused, and so is a protocol-relative `//host` — which reads as
    a path to a human reviewing the form and as a different origin to every browser. Requires
    `notices.manage`.

    Args:
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminOffer | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminOfferWrite,
) -> AdminOffer | Error | None:
    """Add an offer (staff).

     ⚖️ The owner's *"add neew ones too with url to the page or upgrade etc"*. Its copy enters the
    translation pipeline **in this request**, which is what makes his *"they need to translte
    instantly"* true rather than aspirational.

    ⛔ `cta_url` must be an in-app path starting with a single `/` or an absolute `https://` URL. A
    `javascript:` or `data:` scheme is refused, and so is a protocol-relative `//host` — which reads as
    a path to a human reviewing the form and as a different origin to every browser. Requires
    `notices.manage`.

    Args:
        body (AdminOfferWrite): Authoring or editing an offer. Every field is optional on `PATCH`;
            `key`, `title`, `cta_label` and `cta_url` are required on `POST`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminOffer | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
