from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_takeover_create import DomainTakeoverCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainTakeoverCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/domain-takeovers",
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
    *,
    client: AuthenticatedClient | Client,
    body: DomainTakeoverCreate,
) -> Response[Error]:
    """Take an unpaid, claimed domain into our own stock and list it for sale (staff).

     Records a `pending` takeover and starts a workflow after commit. The workflow changes the registrant
    at the registrar to the platform's own contact FIRST; only when the registrar accepts are the
    domain, its claim and its delegation moved to the platform org and an aged-domain listing (`source =
    platform`) created at `price_minor` (integer minor units, USD). A registrar refusal moves nothing
    and marks the takeover `failed`. Refused while the switch is off. Requires
    `platform.domains.register`; audit-logged on the platform (never in the customer's own feed).

    Args:
        body (DomainTakeoverCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: DomainTakeoverCreate,
) -> Error | None:
    """Take an unpaid, claimed domain into our own stock and list it for sale (staff).

     Records a `pending` takeover and starts a workflow after commit. The workflow changes the registrant
    at the registrar to the platform's own contact FIRST; only when the registrar accepts are the
    domain, its claim and its delegation moved to the platform org and an aged-domain listing (`source =
    platform`) created at `price_minor` (integer minor units, USD). A registrar refusal moves nothing
    and marks the takeover `failed`. Refused while the switch is off. Requires
    `platform.domains.register`; audit-logged on the platform (never in the customer's own feed).

    Args:
        body (DomainTakeoverCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainTakeoverCreate,
) -> Response[Error]:
    """Take an unpaid, claimed domain into our own stock and list it for sale (staff).

     Records a `pending` takeover and starts a workflow after commit. The workflow changes the registrant
    at the registrar to the platform's own contact FIRST; only when the registrar accepts are the
    domain, its claim and its delegation moved to the platform org and an aged-domain listing (`source =
    platform`) created at `price_minor` (integer minor units, USD). A registrar refusal moves nothing
    and marks the takeover `failed`. Refused while the switch is off. Requires
    `platform.domains.register`; audit-logged on the platform (never in the customer's own feed).

    Args:
        body (DomainTakeoverCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainTakeoverCreate,
) -> Error | None:
    """Take an unpaid, claimed domain into our own stock and list it for sale (staff).

     Records a `pending` takeover and starts a workflow after commit. The workflow changes the registrant
    at the registrar to the platform's own contact FIRST; only when the registrar accepts are the
    domain, its claim and its delegation moved to the platform org and an aged-domain listing (`source =
    platform`) created at `price_minor` (integer minor units, USD). A registrar refusal moves nothing
    and marks the takeover `failed`. Refused while the switch is off. Requires
    `platform.domains.register`; audit-logged on the platform (never in the customer's own feed).

    Args:
        body (DomainTakeoverCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
