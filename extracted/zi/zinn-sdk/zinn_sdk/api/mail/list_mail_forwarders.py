from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_forwarder_list import MailForwarderList
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/forwarders".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailForwarderList | None:
    if response.status_code == 200:
        response_200 = MailForwarderList.from_dict(response.json())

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
) -> Response[Error | MailForwarderList]:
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
) -> Response[Error | MailForwarderList]:
    """The forwarders on this domain.

     Read through to the mail backend (#662). **Filtered to this service's own domain** — the backend
    lists forwarders per *account*, and one account can hold several domains, so returning its whole set
    would show a customer another domain's routing. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailForwarderList]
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
) -> Error | MailForwarderList | None:
    """The forwarders on this domain.

     Read through to the mail backend (#662). **Filtered to this service's own domain** — the backend
    lists forwarders per *account*, and one account can hold several domains, so returning its whole set
    would show a customer another domain's routing. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailForwarderList
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailForwarderList]:
    """The forwarders on this domain.

     Read through to the mail backend (#662). **Filtered to this service's own domain** — the backend
    lists forwarders per *account*, and one account can hold several domains, so returning its whole set
    would show a customer another domain's routing. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailForwarderList]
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
) -> Error | MailForwarderList | None:
    """The forwarders on this domain.

     Read through to the mail backend (#662). **Filtered to this service's own domain** — the backend
    lists forwarders per *account*, and one account can hold several domains, so returning its whole set
    would show a customer another domain's routing. Requires `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailForwarderList
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
        )
    ).parsed
