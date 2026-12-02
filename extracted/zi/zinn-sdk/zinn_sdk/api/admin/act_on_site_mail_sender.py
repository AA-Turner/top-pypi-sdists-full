from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_site_mail_sender_action import ActOnSiteMailSenderAction
from ...models.act_on_site_mail_sender_body import ActOnSiteMailSenderBody
from ...models.error import Error
from ...models.site_mail_sender import SiteMailSender
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sender_id: UUID,
    action: ActOnSiteMailSenderAction,
    *,
    body: ActOnSiteMailSenderBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/site-senders/{sender_id}/{action}".format(
            sender_id=quote(str(sender_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteMailSender | None:
    if response.status_code == 200:
        response_200 = SiteMailSender.from_dict(response.json())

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
) -> Response[Error | SiteMailSender]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sender_id: UUID,
    action: ActOnSiteMailSenderAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnSiteMailSenderBody | Unset = UNSET,
) -> Response[Error | SiteMailSender]:
    """Block, unblock, re-check or release one site's website mail (staff, audit-logged).

     `block` (needs `reason`) switches the identity's sending off ON THE RELAY and rotates its
    credential; `unblock` switches it back on with a fresh credential written to the box; `recheck` re-
    proves the credential from the box now and repairs it when it does not prove; `release` (#8822,
    docs/947 §10) lets the site's HELD mail out — the relay skips the spam check and the daily cap for
    this identity for an hour (`released_until`), so the messages waiting in the site's queue on its box
    go out on the next retry (every 5 minutes). An unreachable relay answers 503 and nothing is
    recorded. Requires staff + `platform.mail_relay.manage`.

    Args:
        sender_id (UUID):
        action (ActOnSiteMailSenderAction):
        body (ActOnSiteMailSenderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSender]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sender_id: UUID,
    action: ActOnSiteMailSenderAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnSiteMailSenderBody | Unset = UNSET,
) -> Error | SiteMailSender | None:
    """Block, unblock, re-check or release one site's website mail (staff, audit-logged).

     `block` (needs `reason`) switches the identity's sending off ON THE RELAY and rotates its
    credential; `unblock` switches it back on with a fresh credential written to the box; `recheck` re-
    proves the credential from the box now and repairs it when it does not prove; `release` (#8822,
    docs/947 §10) lets the site's HELD mail out — the relay skips the spam check and the daily cap for
    this identity for an hour (`released_until`), so the messages waiting in the site's queue on its box
    go out on the next retry (every 5 minutes). An unreachable relay answers 503 and nothing is
    recorded. Requires staff + `platform.mail_relay.manage`.

    Args:
        sender_id (UUID):
        action (ActOnSiteMailSenderAction):
        body (ActOnSiteMailSenderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSender
    """

    return sync_detailed(
        sender_id=sender_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sender_id: UUID,
    action: ActOnSiteMailSenderAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnSiteMailSenderBody | Unset = UNSET,
) -> Response[Error | SiteMailSender]:
    """Block, unblock, re-check or release one site's website mail (staff, audit-logged).

     `block` (needs `reason`) switches the identity's sending off ON THE RELAY and rotates its
    credential; `unblock` switches it back on with a fresh credential written to the box; `recheck` re-
    proves the credential from the box now and repairs it when it does not prove; `release` (#8822,
    docs/947 §10) lets the site's HELD mail out — the relay skips the spam check and the daily cap for
    this identity for an hour (`released_until`), so the messages waiting in the site's queue on its box
    go out on the next retry (every 5 minutes). An unreachable relay answers 503 and nothing is
    recorded. Requires staff + `platform.mail_relay.manage`.

    Args:
        sender_id (UUID):
        action (ActOnSiteMailSenderAction):
        body (ActOnSiteMailSenderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMailSender]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sender_id: UUID,
    action: ActOnSiteMailSenderAction,
    *,
    client: AuthenticatedClient | Client,
    body: ActOnSiteMailSenderBody | Unset = UNSET,
) -> Error | SiteMailSender | None:
    """Block, unblock, re-check or release one site's website mail (staff, audit-logged).

     `block` (needs `reason`) switches the identity's sending off ON THE RELAY and rotates its
    credential; `unblock` switches it back on with a fresh credential written to the box; `recheck` re-
    proves the credential from the box now and repairs it when it does not prove; `release` (#8822,
    docs/947 §10) lets the site's HELD mail out — the relay skips the spam check and the daily cap for
    this identity for an hour (`released_until`), so the messages waiting in the site's queue on its box
    go out on the next retry (every 5 minutes). An unreachable relay answers 503 and nothing is
    recorded. Requires staff + `platform.mail_relay.manage`.

    Args:
        sender_id (UUID):
        action (ActOnSiteMailSenderAction):
        body (ActOnSiteMailSenderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMailSender
    """

    return (
        await asyncio_detailed(
            sender_id=sender_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
