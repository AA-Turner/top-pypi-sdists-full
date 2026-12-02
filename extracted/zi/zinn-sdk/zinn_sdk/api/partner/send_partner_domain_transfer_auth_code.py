from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.transfer_auth_code_accepted import TransferAuthCodeAccepted
from ...models.transfer_auth_code_request import TransferAuthCodeRequest
from ...types import Response


def _get_kwargs(
    external_id: str,
    order_id: UUID,
    line_id: UUID,
    *,
    body: TransferAuthCodeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/domain-orders/{order_id}/lines/{line_id}/auth-code".format(
            external_id=quote(str(external_id), safe=""),
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TransferAuthCodeAccepted | None:
    if response.status_code == 202:
        response_202 = TransferAuthCodeAccepted.from_dict(response.json())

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
) -> Response[Error | TransferAuthCodeAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TransferAuthCodeRequest,
) -> Response[Error | TransferAuthCodeAccepted]:
    """Send a new authorisation (EPP) code for a transfer the registrar refused.

     For a `domain_transfer` line whose `hold.accepts_new_code` is `true` on `getPartnerDomainOrder` (the
    registrar refused the code). The code is stored as a secret, passed to the registrar exactly as sent
    (only surrounding whitespace is removed) and the transfer is retried at once; read the order again
    for the outcome. A line that is not held for its code is a `409` (`details[].code`
    `not_awaiting_auth_code`); at most 5 codes per line per hour (`429`). Another customer's or another
    partner's line is a `404`. The code is never returned or logged. Requires `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):
        line_id (UUID):
        body (TransferAuthCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferAuthCodeAccepted]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TransferAuthCodeRequest,
) -> Error | TransferAuthCodeAccepted | None:
    """Send a new authorisation (EPP) code for a transfer the registrar refused.

     For a `domain_transfer` line whose `hold.accepts_new_code` is `true` on `getPartnerDomainOrder` (the
    registrar refused the code). The code is stored as a secret, passed to the registrar exactly as sent
    (only surrounding whitespace is removed) and the transfer is retried at once; read the order again
    for the outcome. A line that is not held for its code is a `409` (`details[].code`
    `not_awaiting_auth_code`); at most 5 codes per line per hour (`429`). Another customer's or another
    partner's line is a `404`. The code is never returned or logged. Requires `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):
        line_id (UUID):
        body (TransferAuthCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferAuthCodeAccepted
    """

    return sync_detailed(
        external_id=external_id,
        order_id=order_id,
        line_id=line_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TransferAuthCodeRequest,
) -> Response[Error | TransferAuthCodeAccepted]:
    """Send a new authorisation (EPP) code for a transfer the registrar refused.

     For a `domain_transfer` line whose `hold.accepts_new_code` is `true` on `getPartnerDomainOrder` (the
    registrar refused the code). The code is stored as a secret, passed to the registrar exactly as sent
    (only surrounding whitespace is removed) and the transfer is retried at once; read the order again
    for the outcome. A line that is not held for its code is a `409` (`details[].code`
    `not_awaiting_auth_code`); at most 5 codes per line per hour (`429`). Another customer's or another
    partner's line is a `404`. The code is never returned or logged. Requires `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):
        line_id (UUID):
        body (TransferAuthCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferAuthCodeAccepted]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TransferAuthCodeRequest,
) -> Error | TransferAuthCodeAccepted | None:
    """Send a new authorisation (EPP) code for a transfer the registrar refused.

     For a `domain_transfer` line whose `hold.accepts_new_code` is `true` on `getPartnerDomainOrder` (the
    registrar refused the code). The code is stored as a secret, passed to the registrar exactly as sent
    (only surrounding whitespace is removed) and the transfer is retried at once; read the order again
    for the outcome. A line that is not held for its code is a `409` (`details[].code`
    `not_awaiting_auth_code`); at most 5 codes per line per hour (`429`). Another customer's or another
    partner's line is a `404`. The code is never returned or logged. Requires `partner.domains`.

    Args:
        external_id (str):
        order_id (UUID):
        line_id (UUID):
        body (TransferAuthCodeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferAuthCodeAccepted
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            order_id=order_id,
            line_id=line_id,
            client=client,
            body=body,
        )
    ).parsed
