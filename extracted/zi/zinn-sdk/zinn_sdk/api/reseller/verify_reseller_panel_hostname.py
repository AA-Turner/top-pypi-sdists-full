from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand_panel_hostname import BrandPanelHostname
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/brand/panel-hostname/verify",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BrandPanelHostname | Error | None:
    if response.status_code == 200:
        response_200 = BrandPanelHostname.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = BrandPanelHostname.from_dict(response.json())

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
) -> Response[BrandPanelHostname | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandPanelHostname | Error]:
    """Prove your claim, or check whether your panel address is serving.

     With a claim pending: reads the claim's TXT record from a public resolver and, when it carries the
    token, registers the hostname at the edge (`201`, with the `CNAME` to publish). The record missing ⇒
    `422` naming it; the resolver not answering ⇒ `503` and nothing changes. An account not in good
    standing ⇒ `422 NOT_IN_GOOD_STANDING`. A hostname another panel already holds ⇒ `409`, refused
    before the edge is asked. If the hourly check attached the proven claim a moment earlier, `200` with
    the attached hostname — it is never registered twice.

    With a hostname attached: asks the edge for its status **and fetches the URL**, and only says yes
    when both agree. Requires `reseller.manage`.

    ⛔ The edge's own `active` is not the answer. Measured 2026-08-17: a custom hostname reached `active`
    with a valid certificate for the customer's name and returned **HTTP 522** to every visitor, because
    a certificate is not a route. Trusting the status word would have put a dead link in every one of
    that reseller's clients' e-mail.

    `errors` carries the edge's own words when it is not progressing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandPanelHostname | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> BrandPanelHostname | Error | None:
    """Prove your claim, or check whether your panel address is serving.

     With a claim pending: reads the claim's TXT record from a public resolver and, when it carries the
    token, registers the hostname at the edge (`201`, with the `CNAME` to publish). The record missing ⇒
    `422` naming it; the resolver not answering ⇒ `503` and nothing changes. An account not in good
    standing ⇒ `422 NOT_IN_GOOD_STANDING`. A hostname another panel already holds ⇒ `409`, refused
    before the edge is asked. If the hourly check attached the proven claim a moment earlier, `200` with
    the attached hostname — it is never registered twice.

    With a hostname attached: asks the edge for its status **and fetches the URL**, and only says yes
    when both agree. Requires `reseller.manage`.

    ⛔ The edge's own `active` is not the answer. Measured 2026-08-17: a custom hostname reached `active`
    with a valid certificate for the customer's name and returned **HTTP 522** to every visitor, because
    a certificate is not a route. Trusting the status word would have put a dead link in every one of
    that reseller's clients' e-mail.

    `errors` carries the edge's own words when it is not progressing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandPanelHostname | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[BrandPanelHostname | Error]:
    """Prove your claim, or check whether your panel address is serving.

     With a claim pending: reads the claim's TXT record from a public resolver and, when it carries the
    token, registers the hostname at the edge (`201`, with the `CNAME` to publish). The record missing ⇒
    `422` naming it; the resolver not answering ⇒ `503` and nothing changes. An account not in good
    standing ⇒ `422 NOT_IN_GOOD_STANDING`. A hostname another panel already holds ⇒ `409`, refused
    before the edge is asked. If the hourly check attached the proven claim a moment earlier, `200` with
    the attached hostname — it is never registered twice.

    With a hostname attached: asks the edge for its status **and fetches the URL**, and only says yes
    when both agree. Requires `reseller.manage`.

    ⛔ The edge's own `active` is not the answer. Measured 2026-08-17: a custom hostname reached `active`
    with a valid certificate for the customer's name and returned **HTTP 522** to every visitor, because
    a certificate is not a route. Trusting the status word would have put a dead link in every one of
    that reseller's clients' e-mail.

    `errors` carries the edge's own words when it is not progressing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BrandPanelHostname | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> BrandPanelHostname | Error | None:
    """Prove your claim, or check whether your panel address is serving.

     With a claim pending: reads the claim's TXT record from a public resolver and, when it carries the
    token, registers the hostname at the edge (`201`, with the `CNAME` to publish). The record missing ⇒
    `422` naming it; the resolver not answering ⇒ `503` and nothing changes. An account not in good
    standing ⇒ `422 NOT_IN_GOOD_STANDING`. A hostname another panel already holds ⇒ `409`, refused
    before the edge is asked. If the hourly check attached the proven claim a moment earlier, `200` with
    the attached hostname — it is never registered twice.

    With a hostname attached: asks the edge for its status **and fetches the URL**, and only says yes
    when both agree. Requires `reseller.manage`.

    ⛔ The edge's own `active` is not the answer. Measured 2026-08-17: a custom hostname reached `active`
    with a valid certificate for the customer's name and returned **HTTP 522** to every visitor, because
    a certificate is not a route. Trusting the status word would have put a dead link in every one of
    that reseller's clients' e-mail.

    `errors` carries the edge's own words when it is not progressing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BrandPanelHostname | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
