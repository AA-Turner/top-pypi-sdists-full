from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_fee_quote import UpdateFeeQuote
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/update-fee-quote".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | UpdateFeeQuote | None:
    if response.status_code == 200:
        response_200 = UpdateFeeQuote.from_dict(response.json())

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
) -> Response[Error | UpdateFeeQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UpdateFeeQuote]:
    """What the registry charges to change this domain's nameservers.

     DOMAINFEE: some registries (.my, .com.tr, .id and others) charge for every nameserver change. The
    Nameservers tab asks this BEFORE Save: when `applies` is true the customer is shown our price in
    their currency and pays a `domain_update_fee` cart line (`domain_id` + `nameservers`), and the paid
    line submits the change automatically. The registry's fee is accepted only up to the wholesale the
    price was built on; anything else holds the paid line for staff. Reads the catalogue only. `applies:
    false` (amount and currency `null`) when the registry charges nothing or the fee cannot be priced in
    this currency. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateFeeQuote]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UpdateFeeQuote | None:
    """What the registry charges to change this domain's nameservers.

     DOMAINFEE: some registries (.my, .com.tr, .id and others) charge for every nameserver change. The
    Nameservers tab asks this BEFORE Save: when `applies` is true the customer is shown our price in
    their currency and pays a `domain_update_fee` cart line (`domain_id` + `nameservers`), and the paid
    line submits the change automatically. The registry's fee is accepted only up to the wholesale the
    price was built on; anything else holds the paid line for staff. Reads the catalogue only. `applies:
    false` (amount and currency `null`) when the registry charges nothing or the fee cannot be priced in
    this currency. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateFeeQuote
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UpdateFeeQuote]:
    """What the registry charges to change this domain's nameservers.

     DOMAINFEE: some registries (.my, .com.tr, .id and others) charge for every nameserver change. The
    Nameservers tab asks this BEFORE Save: when `applies` is true the customer is shown our price in
    their currency and pays a `domain_update_fee` cart line (`domain_id` + `nameservers`), and the paid
    line submits the change automatically. The registry's fee is accepted only up to the wholesale the
    price was built on; anything else holds the paid line for staff. Reads the catalogue only. `applies:
    false` (amount and currency `null`) when the registry charges nothing or the fee cannot be priced in
    this currency. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateFeeQuote]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UpdateFeeQuote | None:
    """What the registry charges to change this domain's nameservers.

     DOMAINFEE: some registries (.my, .com.tr, .id and others) charge for every nameserver change. The
    Nameservers tab asks this BEFORE Save: when `applies` is true the customer is shown our price in
    their currency and pays a `domain_update_fee` cart line (`domain_id` + `nameservers`), and the paid
    line submits the change automatically. The registry's fee is accepted only up to the wholesale the
    price was built on; anything else holds the paid line for staff. Reads the catalogue only. `applies:
    false` (amount and currency `null`) when the registry charges nothing or the fee cannot be priced in
    this currency. Requires `sites.view`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateFeeQuote
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
