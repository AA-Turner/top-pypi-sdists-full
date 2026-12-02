from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_mail_recipient_case_action import DecideMailRecipientCaseAction
from ...models.decide_mail_recipient_case_body import DecideMailRecipientCaseBody
from ...models.error import Error
from ...models.mail_recipient_case import MailRecipientCase
from ...types import Response


def _get_kwargs(
    case_id: UUID,
    action: DecideMailRecipientCaseAction,
    *,
    body: DecideMailRecipientCaseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/recipient-watch/{case_id}/{action}".format(
            case_id=quote(str(case_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailRecipientCase | None:
    if response.status_code == 200:
        response_200 = MailRecipientCase.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailRecipientCase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    case_id: UUID,
    action: DecideMailRecipientCaseAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMailRecipientCaseBody,
) -> Response[Error | MailRecipientCase]:
    """Block or dismiss one form-mail watch case (staff, audit-logged).

     `block` puts the recipient on the relay's refusal list; `dismiss` records that it is legitimate (an
    operator's own inbox — the watch never re-opens it) and, on a blocked case, releases it on the
    relay. `reason` is required and kept with the decision. Applied to the relay and read back in the
    same request. Requires staff + `platform.mail_relay.manage`.

    Args:
        case_id (UUID):
        action (DecideMailRecipientCaseAction):
        body (DecideMailRecipientCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientCase]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    action: DecideMailRecipientCaseAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMailRecipientCaseBody,
) -> Error | MailRecipientCase | None:
    """Block or dismiss one form-mail watch case (staff, audit-logged).

     `block` puts the recipient on the relay's refusal list; `dismiss` records that it is legitimate (an
    operator's own inbox — the watch never re-opens it) and, on a blocked case, releases it on the
    relay. `reason` is required and kept with the decision. Applied to the relay and read back in the
    same request. Requires staff + `platform.mail_relay.manage`.

    Args:
        case_id (UUID):
        action (DecideMailRecipientCaseAction):
        body (DecideMailRecipientCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientCase
    """

    return sync_detailed(
        case_id=case_id,
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    action: DecideMailRecipientCaseAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMailRecipientCaseBody,
) -> Response[Error | MailRecipientCase]:
    """Block or dismiss one form-mail watch case (staff, audit-logged).

     `block` puts the recipient on the relay's refusal list; `dismiss` records that it is legitimate (an
    operator's own inbox — the watch never re-opens it) and, on a blocked case, releases it on the
    relay. `reason` is required and kept with the decision. Applied to the relay and read back in the
    same request. Requires staff + `platform.mail_relay.manage`.

    Args:
        case_id (UUID):
        action (DecideMailRecipientCaseAction):
        body (DecideMailRecipientCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientCase]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    action: DecideMailRecipientCaseAction,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMailRecipientCaseBody,
) -> Error | MailRecipientCase | None:
    """Block or dismiss one form-mail watch case (staff, audit-logged).

     `block` puts the recipient on the relay's refusal list; `dismiss` records that it is legitimate (an
    operator's own inbox — the watch never re-opens it) and, on a blocked case, releases it on the
    relay. `reason` is required and kept with the decision. Applied to the relay and read back in the
    same request. Requires staff + `platform.mail_relay.manage`.

    Args:
        case_id (UUID):
        action (DecideMailRecipientCaseAction):
        body (DecideMailRecipientCaseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientCase
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            action=action,
            client=client,
            body=body,
        )
    ).parsed
