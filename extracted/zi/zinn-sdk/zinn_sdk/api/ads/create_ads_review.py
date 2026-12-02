from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_review_spec import AdsReviewSpec
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsReviewSpec,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/reviews".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewSpec,
) -> Response[Error]:
    """Schedule a review; its own Temporal workflow judges it on the due day (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_create`. Closed sets only: `subject` (`results`,
    `change`, `experiment`, `quality`, `funnel`), `options` (`keep`, `pause`, `revert`, `extend`;
    default per subject). The due day is `due_on` or `days` from today (after today, within a year);
    `measure_from` (default today) starts the judged window, and the same number of days before it is
    the baseline. A `change` review names the applied change (`change_id`) whose Undo is its `revert`.
    Pause and Quality Score reviews are Google only (`422 reviewPauseGoogleOnly`,
    `reviewQualityGoogleOnly`). Creating a review changes nothing in the ad account.

    Args:
        connection_id (UUID):
        body (AdsReviewSpec): A scheduled review to create (AUTOREVIEW1, docs/1006 §54). `due_on`
            or `days`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewSpec,
) -> Error | None:
    """Schedule a review; its own Temporal workflow judges it on the due day (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_create`. Closed sets only: `subject` (`results`,
    `change`, `experiment`, `quality`, `funnel`), `options` (`keep`, `pause`, `revert`, `extend`;
    default per subject). The due day is `due_on` or `days` from today (after today, within a year);
    `measure_from` (default today) starts the judged window, and the same number of days before it is
    the baseline. A `change` review names the applied change (`change_id`) whose Undo is its `revert`.
    Pause and Quality Score reviews are Google only (`422 reviewPauseGoogleOnly`,
    `reviewQualityGoogleOnly`). Creating a review changes nothing in the ad account.

    Args:
        connection_id (UUID):
        body (AdsReviewSpec): A scheduled review to create (AUTOREVIEW1, docs/1006 §54). `due_on`
            or `days`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewSpec,
) -> Response[Error]:
    """Schedule a review; its own Temporal workflow judges it on the due day (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_create`. Closed sets only: `subject` (`results`,
    `change`, `experiment`, `quality`, `funnel`), `options` (`keep`, `pause`, `revert`, `extend`;
    default per subject). The due day is `due_on` or `days` from today (after today, within a year);
    `measure_from` (default today) starts the judged window, and the same number of days before it is
    the baseline. A `change` review names the applied change (`change_id`) whose Undo is its `revert`.
    Pause and Quality Score reviews are Google only (`422 reviewPauseGoogleOnly`,
    `reviewQualityGoogleOnly`). Creating a review changes nothing in the ad account.

    Args:
        connection_id (UUID):
        body (AdsReviewSpec): A scheduled review to create (AUTOREVIEW1, docs/1006 §54). `due_on`
            or `days`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsReviewSpec,
) -> Error | None:
    """Schedule a review; its own Temporal workflow judges it on the due day (AUTOREVIEW1).

     Gated on `ads.manage`; audit action `ads.review_create`. Closed sets only: `subject` (`results`,
    `change`, `experiment`, `quality`, `funnel`), `options` (`keep`, `pause`, `revert`, `extend`;
    default per subject). The due day is `due_on` or `days` from today (after today, within a year);
    `measure_from` (default today) starts the judged window, and the same number of days before it is
    the baseline. A `change` review names the applied change (`change_id`) whose Undo is its `revert`.
    Pause and Quality Score reviews are Google only (`422 reviewPauseGoogleOnly`,
    `reviewQualityGoogleOnly`). Creating a review changes nothing in the ad account.

    Args:
        connection_id (UUID):
        body (AdsReviewSpec): A scheduled review to create (AUTOREVIEW1, docs/1006 §54). `due_on`
            or `days`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
