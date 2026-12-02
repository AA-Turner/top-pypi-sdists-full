from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.undo_admin_google_ads_change_response_200 import UndoAdminGoogleAdsChangeResponse200
from ...types import Response


def _get_kwargs(
    finding_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/google-ads/performance/findings/{finding_id}/undo".format(
            finding_id=quote(str(finding_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UndoAdminGoogleAdsChangeResponse200 | None:
    if response.status_code == 200:
        response_200 = UndoAdminGoogleAdsChangeResponse200.from_dict(response.json())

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
) -> Response[Error | UndoAdminGoogleAdsChangeResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdminGoogleAdsChangeResponse200]:
    """Revert one change the autopilot made in the Google Ads account (audited).

     Owner ruling 2026-10-13 ("Full autopilot", docs/1003 §9.4): every automatic change has a one-click
    undo, linked from the daily e-mail. An automatic negative is removed, a paused keyword enabled
    again, an added keyword paused, a budget or CPC-cap change put back (and that campaign left alone
    for 30 days), a ceiling step reverted. The row closes as `undone` and the audit never re-applies it.
    422 `refusal.googleAds.findingClosed` when it was already undone,
    `refusal.googleAds.findingNotActionable` for a row that is not an automatic change (`undoable =
    false`); 503 when Google refuses (nothing changes). Audit action `google_ads.change_undone`.
    Requires `campaigns.manage`.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdminGoogleAdsChangeResponse200]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdminGoogleAdsChangeResponse200 | None:
    """Revert one change the autopilot made in the Google Ads account (audited).

     Owner ruling 2026-10-13 ("Full autopilot", docs/1003 §9.4): every automatic change has a one-click
    undo, linked from the daily e-mail. An automatic negative is removed, a paused keyword enabled
    again, an added keyword paused, a budget or CPC-cap change put back (and that campaign left alone
    for 30 days), a ceiling step reverted. The row closes as `undone` and the audit never re-applies it.
    422 `refusal.googleAds.findingClosed` when it was already undone,
    `refusal.googleAds.findingNotActionable` for a row that is not an automatic change (`undoable =
    false`); 503 when Google refuses (nothing changes). Audit action `google_ads.change_undone`.
    Requires `campaigns.manage`.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdminGoogleAdsChangeResponse200
    """

    return sync_detailed(
        finding_id=finding_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdminGoogleAdsChangeResponse200]:
    """Revert one change the autopilot made in the Google Ads account (audited).

     Owner ruling 2026-10-13 ("Full autopilot", docs/1003 §9.4): every automatic change has a one-click
    undo, linked from the daily e-mail. An automatic negative is removed, a paused keyword enabled
    again, an added keyword paused, a budget or CPC-cap change put back (and that campaign left alone
    for 30 days), a ceiling step reverted. The row closes as `undone` and the audit never re-applies it.
    422 `refusal.googleAds.findingClosed` when it was already undone,
    `refusal.googleAds.findingNotActionable` for a row that is not an automatic change (`undoable =
    false`); 503 when Google refuses (nothing changes). Audit action `google_ads.change_undone`.
    Requires `campaigns.manage`.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdminGoogleAdsChangeResponse200]
    """

    kwargs = _get_kwargs(
        finding_id=finding_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    finding_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdminGoogleAdsChangeResponse200 | None:
    """Revert one change the autopilot made in the Google Ads account (audited).

     Owner ruling 2026-10-13 ("Full autopilot", docs/1003 §9.4): every automatic change has a one-click
    undo, linked from the daily e-mail. An automatic negative is removed, a paused keyword enabled
    again, an added keyword paused, a budget or CPC-cap change put back (and that campaign left alone
    for 30 days), a ceiling step reverted. The row closes as `undone` and the audit never re-applies it.
    422 `refusal.googleAds.findingClosed` when it was already undone,
    `refusal.googleAds.findingNotActionable` for a row that is not an automatic change (`undoable =
    false`); 503 when Google refuses (nothing changes). Audit action `google_ads.change_undone`.
    Requires `campaigns.manage`.

    Args:
        finding_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdminGoogleAdsChangeResponse200
    """

    return (
        await asyncio_detailed(
            finding_id=finding_id,
            client=client,
        )
    ).parsed
