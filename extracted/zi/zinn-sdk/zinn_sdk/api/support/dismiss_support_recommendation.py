from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dismiss_support_recommendation_body import DismissSupportRecommendationBody
from ...models.error import Error
from ...models.support_recommendation import SupportRecommendation
from ...types import UNSET, Response, Unset


def _get_kwargs(
    recommendation_id: UUID,
    *,
    body: DismissSupportRecommendationBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/support/recommendations/{recommendation_id}/dismiss".format(
            recommendation_id=quote(str(recommendation_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportRecommendation | None:
    if response.status_code == 200:
        response_200 = SupportRecommendation.from_dict(response.json())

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
) -> Response[Error | SupportRecommendation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    recommendation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissSupportRecommendationBody | Unset = UNSET,
) -> Response[Error | SupportRecommendation]:
    """Staff — mark one recommendation as not counting.

     Records that a staff member decided this recommendation should not count against the customer, with
    who decided and why. ⛔ It does not delete the row: the table exists to be argued with, and a state a
    person can set with no attribution is one nobody can argue with later. Requires staff
    `tickets.manage`.

    Args:
        recommendation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DismissSupportRecommendationBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportRecommendation]
    """

    kwargs = _get_kwargs(
        recommendation_id=recommendation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    recommendation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissSupportRecommendationBody | Unset = UNSET,
) -> Error | SupportRecommendation | None:
    """Staff — mark one recommendation as not counting.

     Records that a staff member decided this recommendation should not count against the customer, with
    who decided and why. ⛔ It does not delete the row: the table exists to be argued with, and a state a
    person can set with no attribution is one nobody can argue with later. Requires staff
    `tickets.manage`.

    Args:
        recommendation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DismissSupportRecommendationBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportRecommendation
    """

    return sync_detailed(
        recommendation_id=recommendation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    recommendation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissSupportRecommendationBody | Unset = UNSET,
) -> Response[Error | SupportRecommendation]:
    """Staff — mark one recommendation as not counting.

     Records that a staff member decided this recommendation should not count against the customer, with
    who decided and why. ⛔ It does not delete the row: the table exists to be argued with, and a state a
    person can set with no attribution is one nobody can argue with later. Requires staff
    `tickets.manage`.

    Args:
        recommendation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DismissSupportRecommendationBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportRecommendation]
    """

    kwargs = _get_kwargs(
        recommendation_id=recommendation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    recommendation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DismissSupportRecommendationBody | Unset = UNSET,
) -> Error | SupportRecommendation | None:
    """Staff — mark one recommendation as not counting.

     Records that a staff member decided this recommendation should not count against the customer, with
    who decided and why. ⛔ It does not delete the row: the table exists to be argued with, and a state a
    person can set with no attribution is one nobody can argue with later. Requires staff
    `tickets.manage`.

    Args:
        recommendation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DismissSupportRecommendationBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportRecommendation
    """

    return (
        await asyncio_detailed(
            recommendation_id=recommendation_id,
            client=client,
            body=body,
        )
    ).parsed
