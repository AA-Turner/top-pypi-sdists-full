from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_deliverability import MailDeliverability
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/deliverability".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailDeliverability | None:
    if response.status_code == 200:
        response_200 = MailDeliverability.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailDeliverability]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDeliverability]:
    """SPF, DKIM and DMARC state for a domain that already has email.

     Whether this domain's mail is set up to be **delivered** - the question a customer asks when their
    messages land in spam. ⛔ A different question from `/preflight`, which asks what setting mail up
    here would destroy; both read the same underlying report so a preview and the fix cannot disagree.
    `fixable` is false when the apex MX belongs to somebody else or the zone cannot be read, because a
    one-click apply would then either destroy working mail or write blind. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverability]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailDeliverability | None:
    """SPF, DKIM and DMARC state for a domain that already has email.

     Whether this domain's mail is set up to be **delivered** - the question a customer asks when their
    messages land in spam. ⛔ A different question from `/preflight`, which asks what setting mail up
    here would destroy; both read the same underlying report so a preview and the fix cannot disagree.
    `fixable` is false when the apex MX belongs to somebody else or the zone cannot be read, because a
    one-click apply would then either destroy working mail or write blind. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverability
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDeliverability]:
    """SPF, DKIM and DMARC state for a domain that already has email.

     Whether this domain's mail is set up to be **delivered** - the question a customer asks when their
    messages land in spam. ⛔ A different question from `/preflight`, which asks what setting mail up
    here would destroy; both read the same underlying report so a preview and the fix cannot disagree.
    `fixable` is false when the apex MX belongs to somebody else or the zone cannot be read, because a
    one-click apply would then either destroy working mail or write blind. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDeliverability]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailDeliverability | None:
    """SPF, DKIM and DMARC state for a domain that already has email.

     Whether this domain's mail is set up to be **delivered** - the question a customer asks when their
    messages land in spam. ⛔ A different question from `/preflight`, which asks what setting mail up
    here would destroy; both read the same underlying report so a preview and the fix cannot disagree.
    `fixable` is false when the apex MX belongs to somebody else or the zone cannot be read, because a
    one-click apply would then either destroy working mail or write blind. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDeliverability
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
