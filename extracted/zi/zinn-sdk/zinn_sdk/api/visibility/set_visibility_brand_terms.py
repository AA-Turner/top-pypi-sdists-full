from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_serp_page import BrandSerpPage
from ...models.error import Error
from ...models.set_visibility_brand_terms_body import SetVisibilityBrandTermsBody
from ...types import Response


def _get_kwargs(
    target_id: UUID,
    *,
    body: SetVisibilityBrandTermsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/visibility/targets/{target_id}/brand-serp".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BrandSerpPage | Error | None:
    if response.status_code == 200:
        response_200 = BrandSerpPage.from_dict(response.json())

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
) -> Response[BrandSerpPage | Error]:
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
    body: SetVisibilityBrandTermsBody,
) -> Response[BrandSerpPage | Error]:
    """Set the brand searches whose first Google page is watched (the brand and up to four variants).

     Each search is one check per run at the per-check price, so the list is the bill the customer
    chooses. An empty list watches the brand name. `422` for more than five searches or one longer than
    120 characters — refused, never truncated.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityBrandTermsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSerpPage | Error]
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
    body: SetVisibilityBrandTermsBody,
) -> BrandSerpPage | Error | None:
    """Set the brand searches whose first Google page is watched (the brand and up to four variants).

     Each search is one check per run at the per-check price, so the list is the bill the customer
    chooses. An empty list watches the brand name. `422` for more than five searches or one longer than
    120 characters — refused, never truncated.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityBrandTermsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSerpPage | Error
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
    body: SetVisibilityBrandTermsBody,
) -> Response[BrandSerpPage | Error]:
    """Set the brand searches whose first Google page is watched (the brand and up to four variants).

     Each search is one check per run at the per-check price, so the list is the bill the customer
    chooses. An empty list watches the brand name. `422` for more than five searches or one longer than
    120 characters — refused, never truncated.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityBrandTermsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandSerpPage | Error]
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
    body: SetVisibilityBrandTermsBody,
) -> BrandSerpPage | Error | None:
    """Set the brand searches whose first Google page is watched (the brand and up to four variants).

     Each search is one check per run at the per-check price, so the list is the bill the customer
    chooses. An empty list watches the brand name. `422` for more than five searches or one longer than
    120 characters — refused, never truncated.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetVisibilityBrandTermsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandSerpPage | Error
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
