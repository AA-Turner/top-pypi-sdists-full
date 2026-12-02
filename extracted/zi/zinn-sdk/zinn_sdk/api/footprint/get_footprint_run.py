from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.footprint_run_detail import FootprintRunDetail
from ...types import Response


def _get_kwargs(
    run_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/footprint/runs/{run_id}".format(
            run_id=quote(str(run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FootprintRunDetail | None:
    if response.status_code == 200:
        response_200 = FootprintRunDetail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FootprintRunDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FootprintRunDetail]:
    """One footprint check — its findings, its most linked site pairs and each site's state.

     A finding names the organisation's own sites it covers and a count. Its `code` is an opaque
    identifier the dashboard renders as a title, what it means and how to fix it; no measured value is
    ever returned. `owner: platform` marks something we fix for you, which never lowers the score.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintRunDetail]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FootprintRunDetail | None:
    """One footprint check — its findings, its most linked site pairs and each site's state.

     A finding names the organisation's own sites it covers and a count. Its `code` is an opaque
    identifier the dashboard renders as a title, what it means and how to fix it; no measured value is
    ever returned. `owner: platform` marks something we fix for you, which never lowers the score.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintRunDetail
    """

    return sync_detailed(
        run_id=run_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FootprintRunDetail]:
    """One footprint check — its findings, its most linked site pairs and each site's state.

     A finding names the organisation's own sites it covers and a count. Its `code` is an opaque
    identifier the dashboard renders as a title, what it means and how to fix it; no measured value is
    ever returned. `owner: platform` marks something we fix for you, which never lowers the score.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FootprintRunDetail]
    """

    kwargs = _get_kwargs(
        run_id=run_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | FootprintRunDetail | None:
    """One footprint check — its findings, its most linked site pairs and each site's state.

     A finding names the organisation's own sites it covers and a count. Its `code` is an opaque
    identifier the dashboard renders as a title, what it means and how to fix it; no measured value is
    ever returned. `owner: platform` marks something we fix for you, which never lowers the score.

    Args:
        run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FootprintRunDetail
    """

    return (
        await asyncio_detailed(
            run_id=run_id,
            client=client,
        )
    ).parsed
