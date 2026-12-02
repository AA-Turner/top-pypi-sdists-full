from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.decide_ads_change_action import DecideAdsChangeAction
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    change_id: UUID,
    action: DecideAdsChangeAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/changes/{change_id}/{action}".format(
            change_id=quote(str(change_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 200:
        response_200 = AdsChange.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    change_id: UUID,
    action: DecideAdsChangeAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Approve, reject, undo, withdraw, or allow a rejected change again.

     Gated on `ads.manage`; audit action `ads.change_<action>`. `approve` sends exactly the proposed
    request to Google in the background (202); a kill switch, the spend ceiling or the organisation's
    standing can still refuse it (`refused`). When the send meets Google's daily operation allowance the
    change stays `approved` with `summary.deferred_to` (when it is sent — automatically, by the same
    workflow), never refused. za-326 r3: an approval does not override a network's learning phase — an
    automatic change approved while the network says its unit is learning stays `approved` with
    `summary.learning` (`rule`, `network`) and `summary.deferred_to` (when learning is read again), and
    is sent once learning ends. ZA326-FU: the wait stops — the change is `refused` with `error`
    `learningUnread` after 4 re-checks in a row that could not read the learning state, or
    `learningNoEnd` 14 days after the wait began. ZA326-FU5: an approved change whose earlier send was
    interrupted before its answer was recorded is sent again automatically only when it is an absolute
    set (a pause, a budget, a bid); any other change (a create) is `refused` with `error`
    `sendUnconfirmed` and is never sent again blind — the person checks the account — and `withdraw`
    (200) takes the person's approval back while it waits (`rejected`, `summary.withdrawn` `{by, at}`,
    audit action `ads.change_withdraw`; else `notWaitingForLearning`). `undo` sends the change's inverse
    (202) — allowed with the kill switch on; an Undo that meets the same allowance leaves the change
    `applied` with `summary.undo_deferred_to` and is sent after the reset by the same Undo workflow
    (never recorded as failed), even when that is past the Undo window. A rejection binds the item on
    Google, Microsoft Ads and X alike. `reject` answers 200. A rejected negative keyword or keyword
    (same account, text, match type and level) is never proposed or sent again by any producer — the
    gate refuses it `rejectedBefore`, whether or not it still collides — until `allow_again` (200, a
    rejected change only, else `notRejected`; leaves `summary.allowed_again` `{by, at}`);
    `undo_allow_again` (200, else `notAllowedAgain`) puts the rejection back.

    Args:
        change_id (UUID):
        action (DecideAdsChangeAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        change_id=change_id,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    change_id: UUID,
    action: DecideAdsChangeAction,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Approve, reject, undo, withdraw, or allow a rejected change again.

     Gated on `ads.manage`; audit action `ads.change_<action>`. `approve` sends exactly the proposed
    request to Google in the background (202); a kill switch, the spend ceiling or the organisation's
    standing can still refuse it (`refused`). When the send meets Google's daily operation allowance the
    change stays `approved` with `summary.deferred_to` (when it is sent — automatically, by the same
    workflow), never refused. za-326 r3: an approval does not override a network's learning phase — an
    automatic change approved while the network says its unit is learning stays `approved` with
    `summary.learning` (`rule`, `network`) and `summary.deferred_to` (when learning is read again), and
    is sent once learning ends. ZA326-FU: the wait stops — the change is `refused` with `error`
    `learningUnread` after 4 re-checks in a row that could not read the learning state, or
    `learningNoEnd` 14 days after the wait began. ZA326-FU5: an approved change whose earlier send was
    interrupted before its answer was recorded is sent again automatically only when it is an absolute
    set (a pause, a budget, a bid); any other change (a create) is `refused` with `error`
    `sendUnconfirmed` and is never sent again blind — the person checks the account — and `withdraw`
    (200) takes the person's approval back while it waits (`rejected`, `summary.withdrawn` `{by, at}`,
    audit action `ads.change_withdraw`; else `notWaitingForLearning`). `undo` sends the change's inverse
    (202) — allowed with the kill switch on; an Undo that meets the same allowance leaves the change
    `applied` with `summary.undo_deferred_to` and is sent after the reset by the same Undo workflow
    (never recorded as failed), even when that is past the Undo window. A rejection binds the item on
    Google, Microsoft Ads and X alike. `reject` answers 200. A rejected negative keyword or keyword
    (same account, text, match type and level) is never proposed or sent again by any producer — the
    gate refuses it `rejectedBefore`, whether or not it still collides — until `allow_again` (200, a
    rejected change only, else `notRejected`; leaves `summary.allowed_again` `{by, at}`);
    `undo_allow_again` (200, else `notAllowedAgain`) puts the rejection back.

    Args:
        change_id (UUID):
        action (DecideAdsChangeAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return sync_detailed(
        change_id=change_id,
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    change_id: UUID,
    action: DecideAdsChangeAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Approve, reject, undo, withdraw, or allow a rejected change again.

     Gated on `ads.manage`; audit action `ads.change_<action>`. `approve` sends exactly the proposed
    request to Google in the background (202); a kill switch, the spend ceiling or the organisation's
    standing can still refuse it (`refused`). When the send meets Google's daily operation allowance the
    change stays `approved` with `summary.deferred_to` (when it is sent — automatically, by the same
    workflow), never refused. za-326 r3: an approval does not override a network's learning phase — an
    automatic change approved while the network says its unit is learning stays `approved` with
    `summary.learning` (`rule`, `network`) and `summary.deferred_to` (when learning is read again), and
    is sent once learning ends. ZA326-FU: the wait stops — the change is `refused` with `error`
    `learningUnread` after 4 re-checks in a row that could not read the learning state, or
    `learningNoEnd` 14 days after the wait began. ZA326-FU5: an approved change whose earlier send was
    interrupted before its answer was recorded is sent again automatically only when it is an absolute
    set (a pause, a budget, a bid); any other change (a create) is `refused` with `error`
    `sendUnconfirmed` and is never sent again blind — the person checks the account — and `withdraw`
    (200) takes the person's approval back while it waits (`rejected`, `summary.withdrawn` `{by, at}`,
    audit action `ads.change_withdraw`; else `notWaitingForLearning`). `undo` sends the change's inverse
    (202) — allowed with the kill switch on; an Undo that meets the same allowance leaves the change
    `applied` with `summary.undo_deferred_to` and is sent after the reset by the same Undo workflow
    (never recorded as failed), even when that is past the Undo window. A rejection binds the item on
    Google, Microsoft Ads and X alike. `reject` answers 200. A rejected negative keyword or keyword
    (same account, text, match type and level) is never proposed or sent again by any producer — the
    gate refuses it `rejectedBefore`, whether or not it still collides — until `allow_again` (200, a
    rejected change only, else `notRejected`; leaves `summary.allowed_again` `{by, at}`);
    `undo_allow_again` (200, else `notAllowedAgain`) puts the rejection back.

    Args:
        change_id (UUID):
        action (DecideAdsChangeAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        change_id=change_id,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    change_id: UUID,
    action: DecideAdsChangeAction,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Approve, reject, undo, withdraw, or allow a rejected change again.

     Gated on `ads.manage`; audit action `ads.change_<action>`. `approve` sends exactly the proposed
    request to Google in the background (202); a kill switch, the spend ceiling or the organisation's
    standing can still refuse it (`refused`). When the send meets Google's daily operation allowance the
    change stays `approved` with `summary.deferred_to` (when it is sent — automatically, by the same
    workflow), never refused. za-326 r3: an approval does not override a network's learning phase — an
    automatic change approved while the network says its unit is learning stays `approved` with
    `summary.learning` (`rule`, `network`) and `summary.deferred_to` (when learning is read again), and
    is sent once learning ends. ZA326-FU: the wait stops — the change is `refused` with `error`
    `learningUnread` after 4 re-checks in a row that could not read the learning state, or
    `learningNoEnd` 14 days after the wait began. ZA326-FU5: an approved change whose earlier send was
    interrupted before its answer was recorded is sent again automatically only when it is an absolute
    set (a pause, a budget, a bid); any other change (a create) is `refused` with `error`
    `sendUnconfirmed` and is never sent again blind — the person checks the account — and `withdraw`
    (200) takes the person's approval back while it waits (`rejected`, `summary.withdrawn` `{by, at}`,
    audit action `ads.change_withdraw`; else `notWaitingForLearning`). `undo` sends the change's inverse
    (202) — allowed with the kill switch on; an Undo that meets the same allowance leaves the change
    `applied` with `summary.undo_deferred_to` and is sent after the reset by the same Undo workflow
    (never recorded as failed), even when that is past the Undo window. A rejection binds the item on
    Google, Microsoft Ads and X alike. `reject` answers 200. A rejected negative keyword or keyword
    (same account, text, match type and level) is never proposed or sent again by any producer — the
    gate refuses it `rejectedBefore`, whether or not it still collides — until `allow_again` (200, a
    rejected change only, else `notRejected`; leaves `summary.allowed_again` `{by, at}`);
    `undo_allow_again` (200, else `notAllowedAgain`) puts the rejection back.

    Args:
        change_id (UUID):
        action (DecideAdsChangeAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            change_id=change_id,
            action=action,
            client=client,
        )
    ).parsed
