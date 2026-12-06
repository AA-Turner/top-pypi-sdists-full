from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_category_list import KbCategoryList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/help/categories",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbCategoryList | None:
    if response.status_code == 200:
        response_200 = KbCategoryList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | KbCategoryList]:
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
) -> Response[Error | KbCategoryList]:
    """The help sections the signed-in caller may read.

     The panel's help topic tabs. A direct customer gets exactly `GET /v1/public/kb/categories`. A
    reseller's client (ANS-146) gets only the sections that hold at least one article it may read
    through `GET /v1/help/articles`, so no tab opens on our reseller programme, plugin or developer
    guides, or on a product line its reseller does not sell to it.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbCategoryList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | KbCategoryList | None:
    """The help sections the signed-in caller may read.

     The panel's help topic tabs. A direct customer gets exactly `GET /v1/public/kb/categories`. A
    reseller's client (ANS-146) gets only the sections that hold at least one article it may read
    through `GET /v1/help/articles`, so no tab opens on our reseller programme, plugin or developer
    guides, or on a product line its reseller does not sell to it.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbCategoryList
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | KbCategoryList]:
    """The help sections the signed-in caller may read.

     The panel's help topic tabs. A direct customer gets exactly `GET /v1/public/kb/categories`. A
    reseller's client (ANS-146) gets only the sections that hold at least one article it may read
    through `GET /v1/help/articles`, so no tab opens on our reseller programme, plugin or developer
    guides, or on a product line its reseller does not sell to it.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbCategoryList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | KbCategoryList | None:
    """The help sections the signed-in caller may read.

     The panel's help topic tabs. A direct customer gets exactly `GET /v1/public/kb/categories`. A
    reseller's client (ANS-146) gets only the sections that hold at least one article it may read
    through `GET /v1/help/articles`, so no tab opens on our reseller programme, plugin or developer
    guides, or on a product line its reseller does not sell to it.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbCategoryList
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
