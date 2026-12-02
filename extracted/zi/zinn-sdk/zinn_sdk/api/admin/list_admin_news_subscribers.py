from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_news_subscribers_response_200 import ListAdminNewsSubscribersResponse200
from ...models.list_admin_news_subscribers_status import ListAdminNewsSubscribersStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListAdminNewsSubscribersStatus | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["q"] = q

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/news-pool/subscribers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminNewsSubscribersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminNewsSubscribersResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdminNewsSubscribersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminNewsSubscribersStatus | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | ListAdminNewsSubscribersResponse200]:
    """The Zinn® news consent records (staff).

     Requires `campaigns.view`. `422` for an unknown status.

    Args:
        status (ListAdminNewsSubscribersStatus | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminNewsSubscribersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        q=q,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminNewsSubscribersStatus | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | ListAdminNewsSubscribersResponse200 | None:
    """The Zinn® news consent records (staff).

     Requires `campaigns.view`. `422` for an unknown status.

    Args:
        status (ListAdminNewsSubscribersStatus | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminNewsSubscribersResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
        q=q,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminNewsSubscribersStatus | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | ListAdminNewsSubscribersResponse200]:
    """The Zinn® news consent records (staff).

     Requires `campaigns.view`. `422` for an unknown status.

    Args:
        status (ListAdminNewsSubscribersStatus | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminNewsSubscribersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        q=q,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminNewsSubscribersStatus | Unset = UNSET,
    q: str | Unset = UNSET,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | ListAdminNewsSubscribersResponse200 | None:
    """The Zinn® news consent records (staff).

     Requires `campaigns.view`. `422` for an unknown status.

    Args:
        status (ListAdminNewsSubscribersStatus | Unset):
        q (str | Unset):
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminNewsSubscribersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            q=q,
            limit=limit,
            offset=offset,
        )
    ).parsed
