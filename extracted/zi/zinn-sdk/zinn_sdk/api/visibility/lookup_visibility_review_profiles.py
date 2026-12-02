from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.lookup_visibility_review_profiles_body import LookupVisibilityReviewProfilesBody
from ...models.visibility_target import VisibilityTarget
from ...types import UNSET, Response, Unset


def _get_kwargs(
    target_id: UUID,
    *,
    body: LookupVisibilityReviewProfilesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/visibility/targets/{target_id}/review-profile-lookup".format(
            target_id=quote(str(target_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilityTarget | None:
    if response.status_code == 202:
        response_202 = VisibilityTarget.from_dict(response.json())

        return response_202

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
) -> Response[Error | VisibilityTarget]:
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
    body: LookupVisibilityReviewProfilesBody | Unset = UNSET,
) -> Response[Error | VisibilityTarget]:
    """Search the review sites for this business.

     Starts a search of Google, Trustpilot and Tripadvisor for the business and returns `202` with the
    target, its `profile_lookup.status` now `running`. The candidates land in `profile_candidates` when
    the search finishes; poll the target. Nothing is confirmed automatically — confirm with
    `setVisibilityReviewProfiles`.

    Included in the reputation add-on, and refused with `403` for an organisation that does not hold it
    or is not in good standing. One search runs per target at a time.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LookupVisibilityReviewProfilesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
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
    body: LookupVisibilityReviewProfilesBody | Unset = UNSET,
) -> Error | VisibilityTarget | None:
    """Search the review sites for this business.

     Starts a search of Google, Trustpilot and Tripadvisor for the business and returns `202` with the
    target, its `profile_lookup.status` now `running`. The candidates land in `profile_candidates` when
    the search finishes; poll the target. Nothing is confirmed automatically — confirm with
    `setVisibilityReviewProfiles`.

    Included in the reputation add-on, and refused with `403` for an organisation that does not hold it
    or is not in good standing. One search runs per target at a time.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LookupVisibilityReviewProfilesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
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
    body: LookupVisibilityReviewProfilesBody | Unset = UNSET,
) -> Response[Error | VisibilityTarget]:
    """Search the review sites for this business.

     Starts a search of Google, Trustpilot and Tripadvisor for the business and returns `202` with the
    target, its `profile_lookup.status` now `running`. The candidates land in `profile_candidates` when
    the search finishes; poll the target. Nothing is confirmed automatically — confirm with
    `setVisibilityReviewProfiles`.

    Included in the reputation add-on, and refused with `403` for an organisation that does not hold it
    or is not in good standing. One search runs per target at a time.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LookupVisibilityReviewProfilesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilityTarget]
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
    body: LookupVisibilityReviewProfilesBody | Unset = UNSET,
) -> Error | VisibilityTarget | None:
    """Search the review sites for this business.

     Starts a search of Google, Trustpilot and Tripadvisor for the business and returns `202` with the
    target, its `profile_lookup.status` now `running`. The candidates land in `profile_candidates` when
    the search finishes; poll the target. Nothing is confirmed automatically — confirm with
    `setVisibilityReviewProfiles`.

    Included in the reputation add-on, and refused with `403` for an organisation that does not hold it
    or is not in good standing. One search runs per target at a time.

    Args:
        target_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LookupVisibilityReviewProfilesBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilityTarget
    """

    return (
        await asyncio_detailed(
            target_id=target_id,
            client=client,
            body=body,
        )
    ).parsed
