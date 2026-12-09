from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_review_list import SiteReviewList
from ...types import UNSET, Response


def _get_kwargs(
    *,
    site: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["site"] = site

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/proof/reviews",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteReviewList | None:
    if response.status_code == 200:
        response_200 = SiteReviewList.from_dict(response.json())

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
) -> Response[Error | SiteReviewList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    site: str,
) -> Response[Error | SiteReviewList]:
    """Real reviews shown on one of our own public sites.

     **Anonymous.** Only reviews that name a platform, a link to the original and a date (ANS-162).
    `count: 0` means the site block renders nothing and emits no `aggregateRating`; `average` is
    computed from the returned rows only and is `null` at zero. Nothing is ever generated.

    Args:
        site (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteReviewList]
    """

    kwargs = _get_kwargs(
        site=site,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    site: str,
) -> Error | SiteReviewList | None:
    """Real reviews shown on one of our own public sites.

     **Anonymous.** Only reviews that name a platform, a link to the original and a date (ANS-162).
    `count: 0` means the site block renders nothing and emits no `aggregateRating`; `average` is
    computed from the returned rows only and is `null` at zero. Nothing is ever generated.

    Args:
        site (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteReviewList
    """

    return sync_detailed(
        client=client,
        site=site,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    site: str,
) -> Response[Error | SiteReviewList]:
    """Real reviews shown on one of our own public sites.

     **Anonymous.** Only reviews that name a platform, a link to the original and a date (ANS-162).
    `count: 0` means the site block renders nothing and emits no `aggregateRating`; `average` is
    computed from the returned rows only and is `null` at zero. Nothing is ever generated.

    Args:
        site (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteReviewList]
    """

    kwargs = _get_kwargs(
        site=site,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    site: str,
) -> Error | SiteReviewList | None:
    """Real reviews shown on one of our own public sites.

     **Anonymous.** Only reviews that name a platform, a link to the original and a date (ANS-162).
    `count: 0` means the site block renders nothing and emits no `aggregateRating`; `average` is
    computed from the returned rows only and is `null` at zero. Nothing is ever generated.

    Args:
        site (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteReviewList
    """

    return (
        await asyncio_detailed(
            client=client,
            site=site,
        )
    ).parsed
