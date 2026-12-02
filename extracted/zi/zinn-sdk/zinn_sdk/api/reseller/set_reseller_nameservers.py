from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_nameservers import ResellerNameservers
from ...models.reseller_nameservers_write import ResellerNameserversWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerNameserversWrite,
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
        "method": "put",
        "url": "/v1/reseller/nameservers",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerNameservers | None:
    if response.status_code == 201:
        response_201 = ResellerNameservers.from_dict(response.json())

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
) -> Response[Error | ResellerNameservers]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerNameserversWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerNameservers]:
    """Claim a domain for your own nameservers.

     From `acme-hosting.com` we build `ns1.acme-hosting.com` and `ns2.acme-hosting.com`, served from Zinn
    Digital®'s own anycast DNS estate. Requires `reseller.manage` and white-label on your plan.

    ⛔ Claiming serves **nothing** yet. The glue records live in *your* domain, at *your* registrar, so
    only you can create them — publish the `A` records this returns, then call `/verify`. Until that
    measurement passes, your clients' zones keep the platform nameservers, because delegating a live
    domain to a nameserver that does not answer takes that domain off the internet.

    A domain Zinn® already operates is refused with `422`; a domain another reseller already holds ⇒
    `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerNameserversWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerNameservers]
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
    body: ResellerNameserversWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerNameservers | None:
    """Claim a domain for your own nameservers.

     From `acme-hosting.com` we build `ns1.acme-hosting.com` and `ns2.acme-hosting.com`, served from Zinn
    Digital®'s own anycast DNS estate. Requires `reseller.manage` and white-label on your plan.

    ⛔ Claiming serves **nothing** yet. The glue records live in *your* domain, at *your* registrar, so
    only you can create them — publish the `A` records this returns, then call `/verify`. Until that
    measurement passes, your clients' zones keep the platform nameservers, because delegating a live
    domain to a nameserver that does not answer takes that domain off the internet.

    A domain Zinn® already operates is refused with `422`; a domain another reseller already holds ⇒
    `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerNameserversWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerNameservers
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerNameserversWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerNameservers]:
    """Claim a domain for your own nameservers.

     From `acme-hosting.com` we build `ns1.acme-hosting.com` and `ns2.acme-hosting.com`, served from Zinn
    Digital®'s own anycast DNS estate. Requires `reseller.manage` and white-label on your plan.

    ⛔ Claiming serves **nothing** yet. The glue records live in *your* domain, at *your* registrar, so
    only you can create them — publish the `A` records this returns, then call `/verify`. Until that
    measurement passes, your clients' zones keep the platform nameservers, because delegating a live
    domain to a nameserver that does not answer takes that domain off the internet.

    A domain Zinn® already operates is refused with `422`; a domain another reseller already holds ⇒
    `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerNameserversWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerNameservers]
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
    body: ResellerNameserversWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerNameservers | None:
    """Claim a domain for your own nameservers.

     From `acme-hosting.com` we build `ns1.acme-hosting.com` and `ns2.acme-hosting.com`, served from Zinn
    Digital®'s own anycast DNS estate. Requires `reseller.manage` and white-label on your plan.

    ⛔ Claiming serves **nothing** yet. The glue records live in *your* domain, at *your* registrar, so
    only you can create them — publish the `A` records this returns, then call `/verify`. Until that
    measurement passes, your clients' zones keep the platform nameservers, because delegating a live
    domain to a nameserver that does not answer takes that domain off the internet.

    A domain Zinn® already operates is refused with `422`; a domain another reseller already holds ⇒
    `409`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerNameserversWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerNameservers
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
