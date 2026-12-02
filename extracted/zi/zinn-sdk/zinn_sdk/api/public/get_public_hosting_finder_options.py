from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_public_hosting_finder_options_response_200 import GetPublicHostingFinderOptionsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/order/finder",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPublicHostingFinderOptionsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPublicHostingFinderOptionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPublicHostingFinderOptionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPublicHostingFinderOptionsResponse200]:
    """The questions the hosting finder may ask, enumerated from the estate.

     The form's own options come from here rather than from the component, and that is the whole reason
    this endpoint exists: a hardcoded CMS list survives the day we stop offering that CMS, and the
    failure is silent in the worst direction — a visitor answers a question we cannot honour and is
    recommended a plan that cannot run their site. `cms` is the union of what our own fleet can install
    and what any active line's application policy allows, plus `static` and `none`, which are about the
    absence of a CMS and so cannot come from an installer inventory.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicHostingFinderOptionsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPublicHostingFinderOptionsResponse200 | None:
    """The questions the hosting finder may ask, enumerated from the estate.

     The form's own options come from here rather than from the component, and that is the whole reason
    this endpoint exists: a hardcoded CMS list survives the day we stop offering that CMS, and the
    failure is silent in the worst direction — a visitor answers a question we cannot honour and is
    recommended a plan that cannot run their site. `cms` is the union of what our own fleet can install
    and what any active line's application policy allows, plus `static` and `none`, which are about the
    absence of a CMS and so cannot come from an installer inventory.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicHostingFinderOptionsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPublicHostingFinderOptionsResponse200]:
    """The questions the hosting finder may ask, enumerated from the estate.

     The form's own options come from here rather than from the component, and that is the whole reason
    this endpoint exists: a hardcoded CMS list survives the day we stop offering that CMS, and the
    failure is silent in the worst direction — a visitor answers a question we cannot honour and is
    recommended a plan that cannot run their site. `cms` is the union of what our own fleet can install
    and what any active line's application policy allows, plus `static` and `none`, which are about the
    absence of a CMS and so cannot come from an installer inventory.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPublicHostingFinderOptionsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPublicHostingFinderOptionsResponse200 | None:
    """The questions the hosting finder may ask, enumerated from the estate.

     The form's own options come from here rather than from the component, and that is the whole reason
    this endpoint exists: a hardcoded CMS list survives the day we stop offering that CMS, and the
    failure is silent in the worst direction — a visitor answers a question we cannot honour and is
    recommended a plan that cannot run their site. `cms` is the union of what our own fleet can install
    and what any active line's application policy allows, plus `static` and `none`, which are about the
    absence of a CMS and so cannot come from an installer inventory.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPublicHostingFinderOptionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
