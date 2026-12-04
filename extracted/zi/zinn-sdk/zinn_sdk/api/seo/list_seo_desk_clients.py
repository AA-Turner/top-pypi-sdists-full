from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_desk_client_list import SeoDeskClientList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-desk/clients",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoDeskClientList | None:
    if response.status_code == 200:
        response_200 = SeoDeskClientList.from_dict(response.json())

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
) -> Response[Error | SeoDeskClientList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoDeskClientList]:
    """The clients on your SEO client desk.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Newest first, with what one rank check costs you.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDeskClientList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoDeskClientList | None:
    """The clients on your SEO client desk.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Newest first, with what one rank check costs you.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDeskClientList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoDeskClientList]:
    """The clients on your SEO client desk.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Newest first, with what one rank check costs you.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDeskClientList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoDeskClientList | None:
    """The clients on your SEO client desk.

     Needs `sites.seo.manage` in the org the desk belongs to (a multi-org caller names it with `org_id`
    or `X-Zinn-Org`). The SEO client desk for customers: the clients YOU run SEO for (desk). Rows are
    your org's only. Newest first, with what one rank check costs you.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDeskClientList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
