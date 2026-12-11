from http import HTTPStatus
from typing import Any, cast
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_outbound_mail_body import CheckOutboundMailBody
from ...models.check_outbound_mail_response_200 import CheckOutboundMailResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CheckOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/outbound-mail/check",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | CheckOutboundMailResponse200 | None:
    if response.status_code == 200:
        response_200 = CheckOutboundMailResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = cast(Any, None)
        return response_422

    if response.status_code == 429:
        response_429 = cast(Any, None)
        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | CheckOutboundMailResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CheckOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | CheckOutboundMailResponse200]:
    """Try a mail service by sending one real message, before saving it.

     Takes the same form as `PUT /v1/outbound-mail` plus an address to send to, and sends one real
    message through the service you typed. NOTHING is stored: no account, no vault entry, no
    verification state, so a wrong key is found out before it replaces a working one. The message
    carries a placeholder instead of a code; the code round trip at `/v1/outbound-mail/test` still
    happens after saving.

    Security: an SMTP host that is, or resolves to, a private, loopback, link-local or metadata address
    is refused (the connection goes to the address that was checked, and TLS still verifies the typed
    name); only ports 25, 465, 587 and 2525 are accepted; the connection times out after 20 seconds;
    each organisation may send 10 checks an hour (a refused attempt counts); and every attempt is audit-
    logged with its outcome.

    Args:
        org_id (UUID | Unset):
        body (CheckOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CheckOutboundMailResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CheckOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Any | CheckOutboundMailResponse200 | None:
    """Try a mail service by sending one real message, before saving it.

     Takes the same form as `PUT /v1/outbound-mail` plus an address to send to, and sends one real
    message through the service you typed. NOTHING is stored: no account, no vault entry, no
    verification state, so a wrong key is found out before it replaces a working one. The message
    carries a placeholder instead of a code; the code round trip at `/v1/outbound-mail/test` still
    happens after saving.

    Security: an SMTP host that is, or resolves to, a private, loopback, link-local or metadata address
    is refused (the connection goes to the address that was checked, and TLS still verifies the typed
    name); only ports 25, 465, 587 and 2525 are accepted; the connection times out after 20 seconds;
    each organisation may send 10 checks an hour (a refused attempt counts); and every attempt is audit-
    logged with its outcome.

    Args:
        org_id (UUID | Unset):
        body (CheckOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CheckOutboundMailResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CheckOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Any | CheckOutboundMailResponse200]:
    """Try a mail service by sending one real message, before saving it.

     Takes the same form as `PUT /v1/outbound-mail` plus an address to send to, and sends one real
    message through the service you typed. NOTHING is stored: no account, no vault entry, no
    verification state, so a wrong key is found out before it replaces a working one. The message
    carries a placeholder instead of a code; the code round trip at `/v1/outbound-mail/test` still
    happens after saving.

    Security: an SMTP host that is, or resolves to, a private, loopback, link-local or metadata address
    is refused (the connection goes to the address that was checked, and TLS still verifies the typed
    name); only ports 25, 465, 587 and 2525 are accepted; the connection times out after 20 seconds;
    each organisation may send 10 checks an hour (a refused attempt counts); and every attempt is audit-
    logged with its outcome.

    Args:
        org_id (UUID | Unset):
        body (CheckOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CheckOutboundMailResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CheckOutboundMailBody,
    org_id: UUID | Unset = UNSET,
) -> Any | CheckOutboundMailResponse200 | None:
    """Try a mail service by sending one real message, before saving it.

     Takes the same form as `PUT /v1/outbound-mail` plus an address to send to, and sends one real
    message through the service you typed. NOTHING is stored: no account, no vault entry, no
    verification state, so a wrong key is found out before it replaces a working one. The message
    carries a placeholder instead of a code; the code round trip at `/v1/outbound-mail/test` still
    happens after saving.

    Security: an SMTP host that is, or resolves to, a private, loopback, link-local or metadata address
    is refused (the connection goes to the address that was checked, and TLS still verifies the typed
    name); only ports 25, 465, 587 and 2525 are accepted; the connection times out after 20 seconds;
    each organisation may send 10 checks an hour (a refused attempt counts); and every attempt is audit-
    logged with its outcome.

    Args:
        org_id (UUID | Unset):
        body (CheckOutboundMailBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CheckOutboundMailResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
