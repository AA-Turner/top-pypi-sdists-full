from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_visibility_domain_options_response_200 import ListVisibilityDomainOptionsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/domain-options",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListVisibilityDomainOptionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListVisibilityDomainOptionsResponse200.from_dict(response.json())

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
) -> Response[Error | ListVisibilityDomainOptionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
) -> Response[Error | ListVisibilityDomainOptionsResponse200]:
    """The organisation's own domains, to pick one to watch.

     Domains this organisation already has with us that match `q` — registered with us, connected to us,
    or attached to a site we host (even when registered elsewhere) — for the watch-a-domain picker. A
    type-ahead page of at most 20; narrow it by typing. Any other domain can still be watched by typing
    it in full. `watched` marks the ones already on the watch-list.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListVisibilityDomainOptionsResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
) -> Error | ListVisibilityDomainOptionsResponse200 | None:
    """The organisation's own domains, to pick one to watch.

     Domains this organisation already has with us that match `q` — registered with us, connected to us,
    or attached to a site we host (even when registered elsewhere) — for the watch-a-domain picker. A
    type-ahead page of at most 20; narrow it by typing. Any other domain can still be watched by typing
    it in full. `watched` marks the ones already on the watch-list.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListVisibilityDomainOptionsResponse200
    """

    return sync_detailed(
        client=client,
        q=q,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
) -> Response[Error | ListVisibilityDomainOptionsResponse200]:
    """The organisation's own domains, to pick one to watch.

     Domains this organisation already has with us that match `q` — registered with us, connected to us,
    or attached to a site we host (even when registered elsewhere) — for the watch-a-domain picker. A
    type-ahead page of at most 20; narrow it by typing. Any other domain can still be watched by typing
    it in full. `watched` marks the ones already on the watch-list.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListVisibilityDomainOptionsResponse200]
    """

    kwargs = _get_kwargs(
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    q: str | Unset = UNSET,
) -> Error | ListVisibilityDomainOptionsResponse200 | None:
    """The organisation's own domains, to pick one to watch.

     Domains this organisation already has with us that match `q` — registered with us, connected to us,
    or attached to a site we host (even when registered elsewhere) — for the watch-a-domain picker. A
    type-ahead page of at most 20; narrow it by typing. Any other domain can still be watched by typing
    it in full. `watched` marks the ones already on the watch-list.

    Args:
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListVisibilityDomainOptionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
        )
    ).parsed
