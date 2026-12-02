from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.gateway_probe import GatewayProbe
from ...models.reseller_gateway_connect import ResellerGatewayConnect
from ...types import UNSET, Response, Unset


def _get_kwargs(
    code: str,
    *,
    body: ResellerGatewayConnect,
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
        "url": "/v1/reseller/gateways/{code}".format(
            code=quote(str(code), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | GatewayProbe | None:
    if response.status_code == 200:
        response_200 = GatewayProbe.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = GatewayProbe.from_dict(response.json())

        return response_201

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
) -> Response[Error | GatewayProbe]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerGatewayConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GatewayProbe]:
    """Connect or re-key your own payment gateway.

     The credentials are checked against the provider with a real authenticated call before anything is
    stored, then written to Vault — never to a database row, a log line, an audit entry or an error
    message. With `validate_only` the check runs and nothing is stored, returning 200 **even when the
    credentials are rejected**, because that is the answer being asked for. During an unpaid reseller
    trial this is refused with a 422 (`refusal.reseller.paidPlanRequired`): taking your clients' money
    through your own gateway needs a paid reseller plan. Requires `reseller.manage`.

    Args:
        code (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerGatewayConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GatewayProbe]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerGatewayConnect,
    org_id: UUID | Unset = UNSET,
) -> Error | GatewayProbe | None:
    """Connect or re-key your own payment gateway.

     The credentials are checked against the provider with a real authenticated call before anything is
    stored, then written to Vault — never to a database row, a log line, an audit entry or an error
    message. With `validate_only` the check runs and nothing is stored, returning 200 **even when the
    credentials are rejected**, because that is the answer being asked for. During an unpaid reseller
    trial this is refused with a 422 (`refusal.reseller.paidPlanRequired`): taking your clients' money
    through your own gateway needs a paid reseller plan. Requires `reseller.manage`.

    Args:
        code (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerGatewayConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GatewayProbe
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerGatewayConnect,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GatewayProbe]:
    """Connect or re-key your own payment gateway.

     The credentials are checked against the provider with a real authenticated call before anything is
    stored, then written to Vault — never to a database row, a log line, an audit entry or an error
    message. With `validate_only` the check runs and nothing is stored, returning 200 **even when the
    credentials are rejected**, because that is the answer being asked for. During an unpaid reseller
    trial this is refused with a 422 (`refusal.reseller.paidPlanRequired`): taking your clients' money
    through your own gateway needs a paid reseller plan. Requires `reseller.manage`.

    Args:
        code (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerGatewayConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GatewayProbe]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerGatewayConnect,
    org_id: UUID | Unset = UNSET,
) -> Error | GatewayProbe | None:
    """Connect or re-key your own payment gateway.

     The credentials are checked against the provider with a real authenticated call before anything is
    stored, then written to Vault — never to a database row, a log line, an audit entry or an error
    message. With `validate_only` the check runs and nothing is stored, returning 200 **even when the
    credentials are rejected**, because that is the answer being asked for. During an unpaid reseller
    trial this is refused with a 422 (`refusal.reseller.paidPlanRequired`): taking your clients' money
    through your own gateway needs a paid reseller plan. Requires `reseller.manage`.

    Args:
        code (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerGatewayConnect):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GatewayProbe
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
