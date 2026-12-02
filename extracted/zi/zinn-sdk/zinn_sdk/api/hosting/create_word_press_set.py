from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_set import WordPressSet
from ...models.word_press_set_write import WordPressSetWrite
from ...types import Response


def _get_kwargs(
    *,
    body: WordPressSetWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wordpress/sets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WordPressSet | None:
    if response.status_code == 201:
        response_201 = WordPressSet.from_dict(response.json())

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
) -> Response[Error | WordPressSet]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Response[Error | WordPressSet]:
    """Save a new WordPress plugin/theme set.

     ⛔ A slug is **refused, never sanitised**: letters, digits, hyphens and underscores, never a leading
    hyphen (a wp-cli flag). Slugs are lower-cased and de-duplicated in order. A set holds at most 50
    plugins, an org at most 100 sets, names are unique per org, and a set must hold at least one plugin
    or a theme. The org is the one the request names (`org_id` body field or `X-Zinn-Org`), else the
    caller's only org. Requires `sites.view` and `sites.panel_access`.

    Args:
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSet]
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
    body: WordPressSetWrite,
) -> Error | WordPressSet | None:
    """Save a new WordPress plugin/theme set.

     ⛔ A slug is **refused, never sanitised**: letters, digits, hyphens and underscores, never a leading
    hyphen (a wp-cli flag). Slugs are lower-cased and de-duplicated in order. A set holds at most 50
    plugins, an org at most 100 sets, names are unique per org, and a set must hold at least one plugin
    or a theme. The org is the one the request names (`org_id` body field or `X-Zinn-Org`), else the
    caller's only org. Requires `sites.view` and `sites.panel_access`.

    Args:
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSet
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Response[Error | WordPressSet]:
    """Save a new WordPress plugin/theme set.

     ⛔ A slug is **refused, never sanitised**: letters, digits, hyphens and underscores, never a leading
    hyphen (a wp-cli flag). Slugs are lower-cased and de-duplicated in order. A set holds at most 50
    plugins, an org at most 100 sets, names are unique per org, and a set must hold at least one plugin
    or a theme. The org is the one the request names (`org_id` body field or `X-Zinn-Org`), else the
    caller's only org. Requires `sites.view` and `sites.panel_access`.

    Args:
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressSet]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: WordPressSetWrite,
) -> Error | WordPressSet | None:
    """Save a new WordPress plugin/theme set.

     ⛔ A slug is **refused, never sanitised**: letters, digits, hyphens and underscores, never a leading
    hyphen (a wp-cli flag). Slugs are lower-cased and de-duplicated in order. A set holds at most 50
    plugins, an org at most 100 sets, names are unique per org, and a set must hold at least one plugin
    or a theme. The org is the one the request names (`org_id` body field or `X-Zinn-Org`), else the
    caller's only org. Requires `sites.view` and `sites.panel_access`.

    Args:
        body (WordPressSetWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressSet
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
