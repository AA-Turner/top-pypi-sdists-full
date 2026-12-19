from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_sample_list import VisibilitySampleList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/visibility/samples",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilitySampleList | None:
    if response.status_code == 200:
        response_200 = VisibilitySampleList.from_dict(response.json())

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
) -> Response[Error | VisibilitySampleList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilitySampleList]:
    """Every published sample reading, one per visibility tool.

     The published samples a locked visibility tool shows, all in one call, so a screen with several
    locked tools asks once and never makes a request that fails for a tool with no sample. Same copy and
    same rules as `getVisibilitySample`: real results of Zinn Digital®'s OWN sites, published by staff,
    catalogue data read from a published table; no organisation's audit is read. A tool with no
    published sample is simply not in the list (an empty list when none is published).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilitySampleList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilitySampleList | None:
    """Every published sample reading, one per visibility tool.

     The published samples a locked visibility tool shows, all in one call, so a screen with several
    locked tools asks once and never makes a request that fails for a tool with no sample. Same copy and
    same rules as `getVisibilitySample`: real results of Zinn Digital®'s OWN sites, published by staff,
    catalogue data read from a published table; no organisation's audit is read. A tool with no
    published sample is simply not in the list (an empty list when none is published).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilitySampleList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | VisibilitySampleList]:
    """Every published sample reading, one per visibility tool.

     The published samples a locked visibility tool shows, all in one call, so a screen with several
    locked tools asks once and never makes a request that fails for a tool with no sample. Same copy and
    same rules as `getVisibilitySample`: real results of Zinn Digital®'s OWN sites, published by staff,
    catalogue data read from a published table; no organisation's audit is read. A tool with no
    published sample is simply not in the list (an empty list when none is published).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilitySampleList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | VisibilitySampleList | None:
    """Every published sample reading, one per visibility tool.

     The published samples a locked visibility tool shows, all in one call, so a screen with several
    locked tools asks once and never makes a request that fails for a tool with no sample. Same copy and
    same rules as `getVisibilitySample`: real results of Zinn Digital®'s OWN sites, published by staff,
    catalogue data read from a published table; no organisation's audit is read. A tool with no
    published sample is simply not in the list (an empty list when none is published).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilitySampleList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
