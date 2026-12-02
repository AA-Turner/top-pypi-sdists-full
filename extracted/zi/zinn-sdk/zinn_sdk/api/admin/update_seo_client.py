from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_client_detail import SeoClientDetail
from ...models.seo_client_update_input import SeoClientUpdateInput
from ...types import Response


def _get_kwargs(
    engagement_id: UUID,
    *,
    body: SeoClientUpdateInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/seo-clients/{engagement_id}".format(
            engagement_id=quote(str(engagement_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoClientDetail | None:
    if response.status_code == 200:
        response_200 = SeoClientDetail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoClientDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientUpdateInput,
) -> Response[Error | SeoClientDetail]:
    """Edit a client's details, onboarding answers and keywords.

     **Staff only** (`seo.clients.manage`). Partial: only the fields sent change. Never the money fields
    (fee, currency, start date, payment method, wallet). A keyword whose score did not change keeps its
    score date; a changed score is re-stamped today and keeps the "became harder" flag. Setting Search
    Console access to `not_given` opens one staff reminder; any other value closes it. Audited as
    `seo_client.updated`.

    Args:
        engagement_id (UUID):
        body (SeoClientUpdateInput): Every field optional; only the fields sent change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientUpdateInput,
) -> Error | SeoClientDetail | None:
    """Edit a client's details, onboarding answers and keywords.

     **Staff only** (`seo.clients.manage`). Partial: only the fields sent change. Never the money fields
    (fee, currency, start date, payment method, wallet). A keyword whose score did not change keeps its
    score date; a changed score is re-stamped today and keeps the "became harder" flag. Setting Search
    Console access to `not_given` opens one staff reminder; any other value closes it. Audited as
    `seo_client.updated`.

    Args:
        engagement_id (UUID):
        body (SeoClientUpdateInput): Every field optional; only the fields sent change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return sync_detailed(
        engagement_id=engagement_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientUpdateInput,
) -> Response[Error | SeoClientDetail]:
    """Edit a client's details, onboarding answers and keywords.

     **Staff only** (`seo.clients.manage`). Partial: only the fields sent change. Never the money fields
    (fee, currency, start date, payment method, wallet). A keyword whose score did not change keeps its
    score date; a changed score is re-stamped today and keeps the "became harder" flag. Setting Search
    Console access to `not_given` opens one staff reminder; any other value closes it. Audited as
    `seo_client.updated`.

    Args:
        engagement_id (UUID):
        body (SeoClientUpdateInput): Every field optional; only the fields sent change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoClientDetail]
    """

    kwargs = _get_kwargs(
        engagement_id=engagement_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    engagement_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SeoClientUpdateInput,
) -> Error | SeoClientDetail | None:
    """Edit a client's details, onboarding answers and keywords.

     **Staff only** (`seo.clients.manage`). Partial: only the fields sent change. Never the money fields
    (fee, currency, start date, payment method, wallet). A keyword whose score did not change keeps its
    score date; a changed score is re-stamped today and keeps the "became harder" flag. Setting Search
    Console access to `not_given` opens one staff reminder; any other value closes it. Audited as
    `seo_client.updated`.

    Args:
        engagement_id (UUID):
        body (SeoClientUpdateInput): Every field optional; only the fields sent change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoClientDetail
    """

    return (
        await asyncio_detailed(
            engagement_id=engagement_id,
            client=client,
            body=body,
        )
    ).parsed
