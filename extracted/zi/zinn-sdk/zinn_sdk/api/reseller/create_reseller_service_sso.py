from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_service_sso import ResellerServiceSso
from ...models.reseller_service_sso_request import ResellerServiceSsoRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: ResellerServiceSsoRequest | Unset = UNSET,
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
        "url": "/v1/reseller/services/{site_id}/sso".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerServiceSso | None:
    if response.status_code == 201:
        response_201 = ResellerServiceSso.from_dict(response.json())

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
) -> Response[Error | ResellerServiceSso]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceSsoRequest | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerServiceSso]:
    """A one-time sign-in link into the panel for this client.

     Mints a single-use, short-lived URL that drops your client straight into their own account in the
    panel, already signed in, with no password to remember. This is what the "Log in to your hosting"
    button in your billing panel or on your WordPress site opens. Requires `reseller.provision`.

    The ticket travels in the URL **fragment**, so it is never sent to a server, never appears in a
    `Referer` and never reaches an access log. It is good for a few minutes and can be redeemed once.
    The session it opens is confined to that one client organization and is audit-logged against you,
    not against them.

    **Just-in-time sign-in.** When the client organization has nobody in it yet (a client your billing
    module created), send the billing client's own email in `client_email`: the first sign-on creates
    that one person as the owner of that client organization only, signs them in and sends no email;
    every later sign-on reuses them. An address that already belongs to another account is never linked
    (409). Without `client_email` such a client is a 409 as before.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceSsoRequest | Unset): The billing client's own details. Used only when
            the client organization has nobody in it yet; ignored otherwise.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServiceSso]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceSsoRequest | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerServiceSso | None:
    """A one-time sign-in link into the panel for this client.

     Mints a single-use, short-lived URL that drops your client straight into their own account in the
    panel, already signed in, with no password to remember. This is what the "Log in to your hosting"
    button in your billing panel or on your WordPress site opens. Requires `reseller.provision`.

    The ticket travels in the URL **fragment**, so it is never sent to a server, never appears in a
    `Referer` and never reaches an access log. It is good for a few minutes and can be redeemed once.
    The session it opens is confined to that one client organization and is audit-logged against you,
    not against them.

    **Just-in-time sign-in.** When the client organization has nobody in it yet (a client your billing
    module created), send the billing client's own email in `client_email`: the first sign-on creates
    that one person as the owner of that client organization only, signs them in and sends no email;
    every later sign-on reuses them. An address that already belongs to another account is never linked
    (409). Without `client_email` such a client is a 409 as before.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceSsoRequest | Unset): The billing client's own details. Used only when
            the client organization has nobody in it yet; ignored otherwise.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServiceSso
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceSsoRequest | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerServiceSso]:
    """A one-time sign-in link into the panel for this client.

     Mints a single-use, short-lived URL that drops your client straight into their own account in the
    panel, already signed in, with no password to remember. This is what the "Log in to your hosting"
    button in your billing panel or on your WordPress site opens. Requires `reseller.provision`.

    The ticket travels in the URL **fragment**, so it is never sent to a server, never appears in a
    `Referer` and never reaches an access log. It is good for a few minutes and can be redeemed once.
    The session it opens is confined to that one client organization and is audit-logged against you,
    not against them.

    **Just-in-time sign-in.** When the client organization has nobody in it yet (a client your billing
    module created), send the billing client's own email in `client_email`: the first sign-on creates
    that one person as the owner of that client organization only, signs them in and sends no email;
    every later sign-on reuses them. An address that already belongs to another account is never linked
    (409). Without `client_email` such a client is a 409 as before.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceSsoRequest | Unset): The billing client's own details. Used only when
            the client organization has nobody in it yet; ignored otherwise.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerServiceSso]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerServiceSsoRequest | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerServiceSso | None:
    """A one-time sign-in link into the panel for this client.

     Mints a single-use, short-lived URL that drops your client straight into their own account in the
    panel, already signed in, with no password to remember. This is what the "Log in to your hosting"
    button in your billing panel or on your WordPress site opens. Requires `reseller.provision`.

    The ticket travels in the URL **fragment**, so it is never sent to a server, never appears in a
    `Referer` and never reaches an access log. It is good for a few minutes and can be redeemed once.
    The session it opens is confined to that one client organization and is audit-logged against you,
    not against them.

    **Just-in-time sign-in.** When the client organization has nobody in it yet (a client your billing
    module created), send the billing client's own email in `client_email`: the first sign-on creates
    that one person as the owner of that client organization only, signs them in and sends no email;
    every later sign-on reuses them. An address that already belongs to another account is never linked
    (409). Without `client_email` such a client is a 409 as before.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerServiceSsoRequest | Unset): The billing client's own details. Used only when
            the client organization has nobody in it yet; ignored otherwise.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerServiceSso
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
