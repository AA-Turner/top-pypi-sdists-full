from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_related_list import KbRelatedList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    limit: int | Unset = 3,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/kb/related",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbRelatedList | None:
    if response.status_code == 200:
        response_200 = KbRelatedList.from_dict(response.json())

        return response_200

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
) -> Response[Error | KbRelatedList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = 3,
) -> Response[Error | KbRelatedList]:
    """Every product page's related help articles, for one locale, in one read.

     Anonymous. ⛔ Written for the public site's "Help with this" band. It asked
    `/v1/public/kb?q=<phrase>` once per fixed English phrase per locale — about 2,550 requests on every
    public build, each localizing a 200-row page to show three — and that volume put the engine at its
    autoscaling ceiling during builds (KBRELATED, 2026-11-29). The rankings are precomputed when the
    corpus changes, so this returns all of them for the locale from one ranking read and one translation
    read.

    ⭐ Same answer as the search for a precomputed phrase: published articles in ranked order, the first
    `limit`. A phrase with no precomputed ranking is ABSENT (not an empty list) — absent means "ask the
    search", never "there is no help".

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 3.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbRelatedList]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = 3,
) -> Error | KbRelatedList | None:
    """Every product page's related help articles, for one locale, in one read.

     Anonymous. ⛔ Written for the public site's "Help with this" band. It asked
    `/v1/public/kb?q=<phrase>` once per fixed English phrase per locale — about 2,550 requests on every
    public build, each localizing a 200-row page to show three — and that volume put the engine at its
    autoscaling ceiling during builds (KBRELATED, 2026-11-29). The rankings are precomputed when the
    corpus changes, so this returns all of them for the locale from one ranking read and one translation
    read.

    ⭐ Same answer as the search for a precomputed phrase: published articles in ranked order, the first
    `limit`. A phrase with no precomputed ranking is ABSENT (not an empty list) — absent means "ask the
    search", never "there is no help".

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 3.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbRelatedList
    """

    return sync_detailed(
        client=client,
        locale=locale,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = 3,
) -> Response[Error | KbRelatedList]:
    """Every product page's related help articles, for one locale, in one read.

     Anonymous. ⛔ Written for the public site's "Help with this" band. It asked
    `/v1/public/kb?q=<phrase>` once per fixed English phrase per locale — about 2,550 requests on every
    public build, each localizing a 200-row page to show three — and that volume put the engine at its
    autoscaling ceiling during builds (KBRELATED, 2026-11-29). The rankings are precomputed when the
    corpus changes, so this returns all of them for the locale from one ranking read and one translation
    read.

    ⭐ Same answer as the search for a precomputed phrase: published articles in ranked order, the first
    `limit`. A phrase with no precomputed ranking is ABSENT (not an empty list) — absent means "ask the
    search", never "there is no help".

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 3.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbRelatedList]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = 3,
) -> Error | KbRelatedList | None:
    """Every product page's related help articles, for one locale, in one read.

     Anonymous. ⛔ Written for the public site's "Help with this" band. It asked
    `/v1/public/kb?q=<phrase>` once per fixed English phrase per locale — about 2,550 requests on every
    public build, each localizing a 200-row page to show three — and that volume put the engine at its
    autoscaling ceiling during builds (KBRELATED, 2026-11-29). The rankings are precomputed when the
    corpus changes, so this returns all of them for the locale from one ranking read and one translation
    read.

    ⭐ Same answer as the search for a precomputed phrase: published articles in ranked order, the first
    `limit`. A phrase with no precomputed ranking is ABSENT (not an empty list) — absent means "ask the
    search", never "there is no help".

    Args:
        locale (str | Unset):
        limit (int | Unset):  Default: 3.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbRelatedList
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            limit=limit,
        )
    ).parsed
