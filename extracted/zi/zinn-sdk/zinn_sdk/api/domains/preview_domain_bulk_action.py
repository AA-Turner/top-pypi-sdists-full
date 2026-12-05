from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_bulk_action_request import DomainBulkActionRequest
from ...models.domain_bulk_preview import DomainBulkPreview
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainBulkActionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/bulk-actions/preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainBulkPreview | Error | None:
    if response.status_code == 200:
        response_200 = DomainBulkPreview.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[DomainBulkPreview | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> Response[DomainBulkPreview | Error]:
    """What a bulk domain action would do, per domain, before you confirm it.

     P4-061. For auto-renew on/off, transfer lock on/off, WHOIS privacy on/off, a nameserver change or a
    registrant contact change across a selection, answers **per domain**: `change` (it will be changed),
    `no_change` (already set), `cannot` (with the same refusal the one-domain screen gives: not active
    yet, listed for sale, inside a free domain's stay term), `unsupported` (registered at another
    registrar in an account the customer linked, named in `via`, whose connection cannot write this
    setting yet; the domain's page carries the steps) or `elsewhere` (registered at another registrar no
    linked account holds, so it is changed there). A nameserver change to a domain held in a linked
    account answers `change` with `via`: it is written through that connection.

    ⛔ `POST` for a **read**: nothing is written and no registrar is called. The verb is a transport
    decision, because a selection of several hundred ids does not fit a query string. At most 500 ids
    per call; a domain outside the caller's scope is simply absent. Requires `sites.view`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection
            (P4-061).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainBulkPreview | Error]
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
    body: DomainBulkActionRequest,
) -> DomainBulkPreview | Error | None:
    """What a bulk domain action would do, per domain, before you confirm it.

     P4-061. For auto-renew on/off, transfer lock on/off, WHOIS privacy on/off, a nameserver change or a
    registrant contact change across a selection, answers **per domain**: `change` (it will be changed),
    `no_change` (already set), `cannot` (with the same refusal the one-domain screen gives: not active
    yet, listed for sale, inside a free domain's stay term), `unsupported` (registered at another
    registrar in an account the customer linked, named in `via`, whose connection cannot write this
    setting yet; the domain's page carries the steps) or `elsewhere` (registered at another registrar no
    linked account holds, so it is changed there). A nameserver change to a domain held in a linked
    account answers `change` with `via`: it is written through that connection.

    ⛔ `POST` for a **read**: nothing is written and no registrar is called. The verb is a transport
    decision, because a selection of several hundred ids does not fit a query string. At most 500 ids
    per call; a domain outside the caller's scope is simply absent. Requires `sites.view`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection
            (P4-061).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainBulkPreview | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> Response[DomainBulkPreview | Error]:
    """What a bulk domain action would do, per domain, before you confirm it.

     P4-061. For auto-renew on/off, transfer lock on/off, WHOIS privacy on/off, a nameserver change or a
    registrant contact change across a selection, answers **per domain**: `change` (it will be changed),
    `no_change` (already set), `cannot` (with the same refusal the one-domain screen gives: not active
    yet, listed for sale, inside a free domain's stay term), `unsupported` (registered at another
    registrar in an account the customer linked, named in `via`, whose connection cannot write this
    setting yet; the domain's page carries the steps) or `elsewhere` (registered at another registrar no
    linked account holds, so it is changed there). A nameserver change to a domain held in a linked
    account answers `change` with `via`: it is written through that connection.

    ⛔ `POST` for a **read**: nothing is written and no registrar is called. The verb is a transport
    decision, because a selection of several hundred ids does not fit a query string. At most 500 ids
    per call; a domain outside the caller's scope is simply absent. Requires `sites.view`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection
            (P4-061).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainBulkPreview | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> DomainBulkPreview | Error | None:
    """What a bulk domain action would do, per domain, before you confirm it.

     P4-061. For auto-renew on/off, transfer lock on/off, WHOIS privacy on/off, a nameserver change or a
    registrant contact change across a selection, answers **per domain**: `change` (it will be changed),
    `no_change` (already set), `cannot` (with the same refusal the one-domain screen gives: not active
    yet, listed for sale, inside a free domain's stay term), `unsupported` (registered at another
    registrar in an account the customer linked, named in `via`, whose connection cannot write this
    setting yet; the domain's page carries the steps) or `elsewhere` (registered at another registrar no
    linked account holds, so it is changed there). A nameserver change to a domain held in a linked
    account answers `change` with `via`: it is written through that connection.

    ⛔ `POST` for a **read**: nothing is written and no registrar is called. The verb is a transport
    decision, because a selection of several hundred ids does not fit a query string. At most 500 ids
    per call; a domain outside the caller's scope is simply absent. Requires `sites.view`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection
            (P4-061).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainBulkPreview | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
