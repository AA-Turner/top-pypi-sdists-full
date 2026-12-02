from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.keyword_check import KeywordCheck
from ...models.keyword_check_create import KeywordCheckCreate
from ...types import Response


def _get_kwargs(
    *,
    body: KeywordCheckCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/keyword-checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KeywordCheck | None:
    if response.status_code == 200:
        response_200 = KeywordCheck.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
) -> Response[Error | KeywordCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: KeywordCheckCreate,
) -> Response[Error | KeywordCheck]:
    """Check how hard up to five keywords are to rank for, and which package fits.

     **Anonymous.** Answers each keyword's type (`easy` 0-39, `medium` 40-69, `hard` 70+, measured on
    Google in the chosen country) and the cheapest SEO package the mix fits. Three checks a day per
    visitor; repeats are answered from a 30-day cache. A keyword we could not measure (the daily
    ceiling, or no supplier) comes back with `type: null` and `partial: true`, never a guessed type.

    **Off by default.** While the SEO services sale switch is off this answers `404` and charges no
    budget; see `GET /v1/public/keyword-checks`.

    Args:
        body (KeywordCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KeywordCheck]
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
    body: KeywordCheckCreate,
) -> Error | KeywordCheck | None:
    """Check how hard up to five keywords are to rank for, and which package fits.

     **Anonymous.** Answers each keyword's type (`easy` 0-39, `medium` 40-69, `hard` 70+, measured on
    Google in the chosen country) and the cheapest SEO package the mix fits. Three checks a day per
    visitor; repeats are answered from a 30-day cache. A keyword we could not measure (the daily
    ceiling, or no supplier) comes back with `type: null` and `partial: true`, never a guessed type.

    **Off by default.** While the SEO services sale switch is off this answers `404` and charges no
    budget; see `GET /v1/public/keyword-checks`.

    Args:
        body (KeywordCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KeywordCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: KeywordCheckCreate,
) -> Response[Error | KeywordCheck]:
    """Check how hard up to five keywords are to rank for, and which package fits.

     **Anonymous.** Answers each keyword's type (`easy` 0-39, `medium` 40-69, `hard` 70+, measured on
    Google in the chosen country) and the cheapest SEO package the mix fits. Three checks a day per
    visitor; repeats are answered from a 30-day cache. A keyword we could not measure (the daily
    ceiling, or no supplier) comes back with `type: null` and `partial: true`, never a guessed type.

    **Off by default.** While the SEO services sale switch is off this answers `404` and charges no
    budget; see `GET /v1/public/keyword-checks`.

    Args:
        body (KeywordCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KeywordCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: KeywordCheckCreate,
) -> Error | KeywordCheck | None:
    """Check how hard up to five keywords are to rank for, and which package fits.

     **Anonymous.** Answers each keyword's type (`easy` 0-39, `medium` 40-69, `hard` 70+, measured on
    Google in the chosen country) and the cheapest SEO package the mix fits. Three checks a day per
    visitor; repeats are answered from a 30-day cache. A keyword we could not measure (the daily
    ceiling, or no supplier) comes back with `type: null` and `partial: true`, never a guessed type.

    **Off by default.** While the SEO services sale switch is off this answers `404` and charges no
    budget; see `GET /v1/public/keyword-checks`.

    Args:
        body (KeywordCheckCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KeywordCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
