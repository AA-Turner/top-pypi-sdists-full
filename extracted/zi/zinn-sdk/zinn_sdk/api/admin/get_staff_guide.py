from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_article import KbArticle
from ...types import UNSET, Response, Unset


def _get_kwargs(
    slug: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/kb/guides/{slug}".format(
            slug=quote(str(slug), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbArticle | None:
    if response.status_code == 200:
        response_200 = KbArticle.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | KbArticle]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | KbArticle]:
    """Read one staff guide.

     One published staff guide, localised. Staff only, plus `kb.view`.

    ⛔ A **customer-facing** article is a 404 here, deliberately. Staff who want one open the public
    knowledge base like anyone else. A single endpoint serving both would make every admin help link
    resolve even when its slug was wrong, which is precisely the dead-link class `scripts/kb-slug-
    audit.py` exists to catch — narrow is what makes the audit mean anything.

    Args:
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbArticle]
    """

    kwargs = _get_kwargs(
        slug=slug,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | KbArticle | None:
    """Read one staff guide.

     One published staff guide, localised. Staff only, plus `kb.view`.

    ⛔ A **customer-facing** article is a 404 here, deliberately. Staff who want one open the public
    knowledge base like anyone else. A single endpoint serving both would make every admin help link
    resolve even when its slug was wrong, which is precisely the dead-link class `scripts/kb-slug-
    audit.py` exists to catch — narrow is what makes the audit mean anything.

    Args:
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbArticle
    """

    return sync_detailed(
        slug=slug,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | KbArticle]:
    """Read one staff guide.

     One published staff guide, localised. Staff only, plus `kb.view`.

    ⛔ A **customer-facing** article is a 404 here, deliberately. Staff who want one open the public
    knowledge base like anyone else. A single endpoint serving both would make every admin help link
    resolve even when its slug was wrong, which is precisely the dead-link class `scripts/kb-slug-
    audit.py` exists to catch — narrow is what makes the audit mean anything.

    Args:
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbArticle]
    """

    kwargs = _get_kwargs(
        slug=slug,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | KbArticle | None:
    """Read one staff guide.

     One published staff guide, localised. Staff only, plus `kb.view`.

    ⛔ A **customer-facing** article is a 404 here, deliberately. Staff who want one open the public
    knowledge base like anyone else. A single endpoint serving both would make every admin help link
    resolve even when its slug was wrong, which is precisely the dead-link class `scripts/kb-slug-
    audit.py` exists to catch — narrow is what makes the audit mean anything.

    Args:
        slug (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbArticle
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            locale=locale,
        )
    ).parsed
