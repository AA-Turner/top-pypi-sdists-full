from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_social_competitors_response_200 import ListSocialCompetitorsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/competitors",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSocialCompetitorsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSocialCompetitorsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSocialCompetitorsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | ListSocialCompetitorsResponse200]:
    """The workspace's Zinn® Social benchmark - its own accounts beside up to 10 competitors, with public
    follower counts, growth and posting rate.

     Each account is read once a day through the workspace's own connection on that network (a public
    profile read; nothing is ever posted as or to a competitor). A count the network does not return is
    `null` ("not provided"), never 0.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialCompetitorsResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | ListSocialCompetitorsResponse200 | None:
    """The workspace's Zinn® Social benchmark - its own accounts beside up to 10 competitors, with public
    follower counts, growth and posting rate.

     Each account is read once a day through the workspace's own connection on that network (a public
    profile read; nothing is ever posted as or to a competitor). A count the network does not return is
    `null` ("not provided"), never 0.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialCompetitorsResponse200
    """

    return sync_detailed(
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | ListSocialCompetitorsResponse200]:
    """The workspace's Zinn® Social benchmark - its own accounts beside up to 10 competitors, with public
    follower counts, growth and posting rate.

     Each account is read once a day through the workspace's own connection on that network (a public
    profile read; nothing is ever posted as or to a competitor). A count the network does not return is
    `null` ("not provided"), never 0.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSocialCompetitorsResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | ListSocialCompetitorsResponse200 | None:
    """The workspace's Zinn® Social benchmark - its own accounts beside up to 10 competitors, with public
    follower counts, growth and posting rate.

     Each account is read once a day through the workspace's own connection on that network (a public
    profile read; nothing is ever posted as or to a competitor). A count the network does not return is
    `null` ("not provided"), never 0.

    Args:
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSocialCompetitorsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
        )
    ).parsed
