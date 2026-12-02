from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.my_seo_engagement_list import MySeoEngagementList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo/engagements",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MySeoEngagementList | None:
    if response.status_code == 200:
        response_200 = MySeoEngagementList.from_dict(response.json())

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
) -> Response[Error | MySeoEngagementList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MySeoEngagementList]:
    """The SEO work we run for you — months, payments and monthly reports.

     Needs `billing.view`. Lists every SEO services engagement staff have linked to one of your orgs,
    with each month's due date, amount and whether it is paid, and the reports that are ready to
    download. An empty list when none is linked.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MySeoEngagementList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MySeoEngagementList | None:
    """The SEO work we run for you — months, payments and monthly reports.

     Needs `billing.view`. Lists every SEO services engagement staff have linked to one of your orgs,
    with each month's due date, amount and whether it is paid, and the reports that are ready to
    download. An empty list when none is linked.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MySeoEngagementList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MySeoEngagementList]:
    """The SEO work we run for you — months, payments and monthly reports.

     Needs `billing.view`. Lists every SEO services engagement staff have linked to one of your orgs,
    with each month's due date, amount and whether it is paid, and the reports that are ready to
    download. An empty list when none is linked.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MySeoEngagementList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MySeoEngagementList | None:
    """The SEO work we run for you — months, payments and monthly reports.

     Needs `billing.view`. Lists every SEO services engagement staff have linked to one of your orgs,
    with each month's due date, amount and whether it is paid, and the reports that are ready to
    download. An empty list when none is linked.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MySeoEngagementList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
