from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_template import DnsTemplate
from ...models.dns_template_create import DnsTemplateCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DnsTemplateCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/dns/templates",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DnsTemplate | Error | None:
    if response.status_code == 201:
        response_201 = DnsTemplate.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DnsTemplate | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DnsTemplateCreate,
) -> Response[DnsTemplate | Error]:
    """Save a domain's DNS records as a template.

     P4-063. Captures the domain's own records (A, AAAA, CNAME, TXT, MX, SRV, CAA; never NS or SOA),
    names relative to the zone, at most 50 records, into a template owned by the domain's organisation.
    At most 50 templates per organisation (422 `refusal.dns.templateLimit`); a name already used is 409
    `refusal.dns.templateNameTaken`. Requires `domains.dns.manage` on the domain.

    Args:
        body (DnsTemplateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsTemplate | Error]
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
    body: DnsTemplateCreate,
) -> DnsTemplate | Error | None:
    """Save a domain's DNS records as a template.

     P4-063. Captures the domain's own records (A, AAAA, CNAME, TXT, MX, SRV, CAA; never NS or SOA),
    names relative to the zone, at most 50 records, into a template owned by the domain's organisation.
    At most 50 templates per organisation (422 `refusal.dns.templateLimit`); a name already used is 409
    `refusal.dns.templateNameTaken`. Requires `domains.dns.manage` on the domain.

    Args:
        body (DnsTemplateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsTemplate | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DnsTemplateCreate,
) -> Response[DnsTemplate | Error]:
    """Save a domain's DNS records as a template.

     P4-063. Captures the domain's own records (A, AAAA, CNAME, TXT, MX, SRV, CAA; never NS or SOA),
    names relative to the zone, at most 50 records, into a template owned by the domain's organisation.
    At most 50 templates per organisation (422 `refusal.dns.templateLimit`); a name already used is 409
    `refusal.dns.templateNameTaken`. Requires `domains.dns.manage` on the domain.

    Args:
        body (DnsTemplateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsTemplate | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DnsTemplateCreate,
) -> DnsTemplate | Error | None:
    """Save a domain's DNS records as a template.

     P4-063. Captures the domain's own records (A, AAAA, CNAME, TXT, MX, SRV, CAA; never NS or SOA),
    names relative to the zone, at most 50 records, into a template owned by the domain's organisation.
    At most 50 templates per organisation (422 `refusal.dns.templateLimit`); a name already used is 409
    `refusal.dns.templateNameTaken`. Requires `domains.dns.manage` on the domain.

    Args:
        body (DnsTemplateCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsTemplate | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
