from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_search_progress import DomainSearchProgress
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    search_id: str,
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domains/searches/{search_id}".format(
            search_id=quote(str(search_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainSearchProgress | Error | None:
    if response.status_code == 200:
        response_200 = DomainSearchProgress.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainSearchProgress | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    search_id: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchProgress | Error]:
    """Read an asynchronous domain search's results so far.

     The rows of a search started by `startPublicDomainSearch` that have been answered so far (caller
    order), priced, with a fresh availability token on each available name, plus the names still
    `pending`. A search belongs to the caller that started it and lives for 10 minutes; an unknown,
    expired or another caller's id is `404` (start a new search). Reads no registrar.

    Args:
        search_id (str):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    search_id: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> DomainSearchProgress | Error | None:
    """Read an asynchronous domain search's results so far.

     The rows of a search started by `startPublicDomainSearch` that have been answered so far (caller
    order), priced, with a fresh availability token on each available name, plus the names still
    `pending`. A search belongs to the caller that started it and lives for 10 minutes; an unknown,
    expired or another caller's id is `404` (start a new search). Reads no registrar.

    Args:
        search_id (str):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchProgress | Error
    """

    return sync_detailed(
        search_id=search_id,
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    search_id: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[DomainSearchProgress | Error]:
    """Read an asynchronous domain search's results so far.

     The rows of a search started by `startPublicDomainSearch` that have been answered so far (caller
    order), priced, with a fresh availability token on each available name, plus the names still
    `pending`. A search belongs to the caller that started it and lives for 10 minutes; an unknown,
    expired or another caller's id is `404` (start a new search). Reads no registrar.

    Args:
        search_id (str):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSearchProgress | Error]
    """

    kwargs = _get_kwargs(
        search_id=search_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    search_id: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> DomainSearchProgress | Error | None:
    """Read an asynchronous domain search's results so far.

     The rows of a search started by `startPublicDomainSearch` that have been answered so far (caller
    order), priced, with a fresh availability token on each available name, plus the names still
    `pending`. A search belongs to the caller that started it and lives for 10 minutes; an unknown,
    expired or another caller's id is `404` (start a new search). Reads no registrar.

    Args:
        search_id (str):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSearchProgress | Error
    """

    return (
        await asyncio_detailed(
            search_id=search_id,
            client=client,
            currency=currency,
        )
    ).parsed
