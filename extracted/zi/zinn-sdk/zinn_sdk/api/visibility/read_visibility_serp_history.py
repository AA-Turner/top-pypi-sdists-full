from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.read_visibility_serp_history_body import ReadVisibilitySerpHistoryBody
from ...models.serp_history_page import SerpHistoryPage
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: ReadVisibilitySerpHistoryBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/visibility/targets/{target_id}/serp-history".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SerpHistoryPage | None:
    if response.status_code == 200:
        response_200 = SerpHistoryPage.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SerpHistoryPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ReadVisibilitySerpHistoryBody,
) -> Response[Error | SerpHistoryPage]:
    """Read a tracked keyword's search-result history for this month (free when already read this month).

     Served from the read already made this month at no charge (`charged` false). Otherwise one paid read
    (`price_micros` from Zinn® credits, charged once per keyword per month) that asks the data provider
    only for pages newer than the newest one held. Google only; country markets only. The account's
    standing and the credit balance are asked before the provider is called: `403` for an account not in
    good standing or a balance that does not cover the price, `422` for a Bing/Naver or single-town
    keyword, `503` when the provider cannot answer (nothing charged).

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadVisibilitySerpHistoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SerpHistoryPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ReadVisibilitySerpHistoryBody,
) -> Error | SerpHistoryPage | None:
    """Read a tracked keyword's search-result history for this month (free when already read this month).

     Served from the read already made this month at no charge (`charged` false). Otherwise one paid read
    (`price_micros` from Zinn® credits, charged once per keyword per month) that asks the data provider
    only for pages newer than the newest one held. Google only; country markets only. The account's
    standing and the credit balance are asked before the provider is called: `403` for an account not in
    good standing or a balance that does not cover the price, `422` for a Bing/Naver or single-town
    keyword, `503` when the provider cannot answer (nothing charged).

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadVisibilitySerpHistoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SerpHistoryPage
    """

    return sync_detailed(
        target_id=target_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ReadVisibilitySerpHistoryBody,
) -> Response[Error | SerpHistoryPage]:
    """Read a tracked keyword's search-result history for this month (free when already read this month).

     Served from the read already made this month at no charge (`charged` false). Otherwise one paid read
    (`price_micros` from Zinn® credits, charged once per keyword per month) that asks the data provider
    only for pages newer than the newest one held. Google only; country markets only. The account's
    standing and the credit balance are asked before the provider is called: `403` for an account not in
    good standing or a balance that does not cover the price, `422` for a Bing/Naver or single-town
    keyword, `503` when the provider cannot answer (nothing charged).

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadVisibilitySerpHistoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SerpHistoryPage]
    """

    kwargs = _get_kwargs(
        target_id=target_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    target_id: UUID,
    *,
    client: AuthenticatedClient,
    body: ReadVisibilitySerpHistoryBody,
) -> Error | SerpHistoryPage | None:
    """Read a tracked keyword's search-result history for this month (free when already read this month).

     Served from the read already made this month at no charge (`charged` false). Otherwise one paid read
    (`price_micros` from Zinn® credits, charged once per keyword per month) that asks the data provider
    only for pages newer than the newest one held. Google only; country markets only. The account's
    standing and the credit balance are asked before the provider is called: `403` for an account not in
    good standing or a balance that does not cover the price, `422` for a Bing/Naver or single-town
    keyword, `503` when the provider cannot answer (nothing charged).

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadVisibilitySerpHistoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SerpHistoryPage
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
