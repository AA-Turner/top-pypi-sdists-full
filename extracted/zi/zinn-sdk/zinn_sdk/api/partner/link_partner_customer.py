from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_customer import PartnerCustomer
from ...models.partner_customer_create import PartnerCustomerCreate
from ...types import Response


def _get_kwargs(
    *,
    body: PartnerCustomerCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerCustomer | None:
    if response.status_code == 201:
        response_201 = PartnerCustomer.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerCustomer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerCreate,
) -> Response[Error | PartnerCustomer]:
    """Link (or create) the organization for one of your own customers.

     Idempotent on `external_id` — your own id for that customer. An email we do not know gets a new
    organization under yours, with a billing profile and no members; an email that already has a Zinn
    Digital® account is **never** taken on your say-so and answers `409`, recording a consent request
    the customer answers in their own account. Requires `partner.domains`.

    Args:
        body (PartnerCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerCustomer]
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
    body: PartnerCustomerCreate,
) -> Error | PartnerCustomer | None:
    """Link (or create) the organization for one of your own customers.

     Idempotent on `external_id` — your own id for that customer. An email we do not know gets a new
    organization under yours, with a billing profile and no members; an email that already has a Zinn
    Digital® account is **never** taken on your say-so and answers `409`, recording a consent request
    the customer answers in their own account. Requires `partner.domains`.

    Args:
        body (PartnerCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerCustomer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerCreate,
) -> Response[Error | PartnerCustomer]:
    """Link (or create) the organization for one of your own customers.

     Idempotent on `external_id` — your own id for that customer. An email we do not know gets a new
    organization under yours, with a billing profile and no members; an email that already has a Zinn
    Digital® account is **never** taken on your say-so and answers `409`, recording a consent request
    the customer answers in their own account. Requires `partner.domains`.

    Args:
        body (PartnerCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerCustomer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerCreate,
) -> Error | PartnerCustomer | None:
    """Link (or create) the organization for one of your own customers.

     Idempotent on `external_id` — your own id for that customer. An email we do not know gets a new
    organization under yours, with a billing profile and no members; an email that already has a Zinn
    Digital® account is **never** taken on your say-so and answers `409`, recording a consent request
    the customer answers in their own account. Requires `partner.domains`.

    Args:
        body (PartnerCustomerCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerCustomer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
