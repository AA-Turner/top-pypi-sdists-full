from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reply_seo_business_review_body import ReplySeoBusinessReviewBody
from ...models.reply_seo_business_review_response_200 import ReplySeoBusinessReviewResponse200
from ...types import Response


def _get_kwargs(
    review_id: str,
    *,
    body: ReplySeoBusinessReviewBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google/business/reviews/{review_id}/reply".format(
            review_id=quote(str(review_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReplySeoBusinessReviewResponse200 | None:
    if response.status_code == 200:
        response_200 = ReplySeoBusinessReviewResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReplySeoBusinessReviewResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    review_id: str,
    *,
    client: AuthenticatedClient,
    body: ReplySeoBusinessReviewBody,
) -> Response[Error | ReplySeoBusinessReviewResponse200]:
    """Reply to (or change the reply to) one Google review.

     Audited (`seo_google.review_replied`). Needs the `business` grant and `seo.run`.

    Args:
        review_id (str):
        body (ReplySeoBusinessReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReplySeoBusinessReviewResponse200]
    """

    kwargs = _get_kwargs(
        review_id=review_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    review_id: str,
    *,
    client: AuthenticatedClient,
    body: ReplySeoBusinessReviewBody,
) -> Error | ReplySeoBusinessReviewResponse200 | None:
    """Reply to (or change the reply to) one Google review.

     Audited (`seo_google.review_replied`). Needs the `business` grant and `seo.run`.

    Args:
        review_id (str):
        body (ReplySeoBusinessReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReplySeoBusinessReviewResponse200
    """

    return sync_detailed(
        review_id=review_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    review_id: str,
    *,
    client: AuthenticatedClient,
    body: ReplySeoBusinessReviewBody,
) -> Response[Error | ReplySeoBusinessReviewResponse200]:
    """Reply to (or change the reply to) one Google review.

     Audited (`seo_google.review_replied`). Needs the `business` grant and `seo.run`.

    Args:
        review_id (str):
        body (ReplySeoBusinessReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReplySeoBusinessReviewResponse200]
    """

    kwargs = _get_kwargs(
        review_id=review_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    review_id: str,
    *,
    client: AuthenticatedClient,
    body: ReplySeoBusinessReviewBody,
) -> Error | ReplySeoBusinessReviewResponse200 | None:
    """Reply to (or change the reply to) one Google review.

     Audited (`seo_google.review_replied`). Needs the `business` grant and `seo.run`.

    Args:
        review_id (str):
        body (ReplySeoBusinessReviewBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReplySeoBusinessReviewResponse200
    """

    return (
        await asyncio_detailed(
            review_id=review_id,
            client=client,
            body=body,
        )
    ).parsed
