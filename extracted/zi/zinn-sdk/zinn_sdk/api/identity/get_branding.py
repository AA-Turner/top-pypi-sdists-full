from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.brand import Brand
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
        "method": "get",
        "url": "/v1/branding",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Brand | Error | None:
    if response.status_code == 200:
        response_200 = Brand.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Brand | Error]:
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
) -> Response[Brand | Error]:
    """The brand this customer's panel renders under.

     The name, logo, colour and links the signed-in customer's dashboard paints itself with — their
    agency's or reseller's if they are white-labelled, otherwise Zinn®'s.

    **Always answers, for every authenticated caller.** An organisation with no brand of its own is not
    a `404`: it receives the platform identity with `is_white_label: false`. A nullable answer would
    make every client invent its own fallback, and the second such client is the leak this feature
    exists to close.

    Resolved by walking **up** the organisation tree to the org that owns the brand, and gated on the
    `white_label` entitlement held by that owner — never by the client reading it, who holds no such
    entitlement and never will.

    ⛔ Not gated on a permission key. This answers *"what does your screen look like?"*, not *"may you
    see this data?"* — the payload is the brand the caller is already looking at. It is still
    authenticated and org-scoped, so one tenant cannot ask what another tenant's panel looks like.

    **`Cache-Control: private, no-store`** — this response is never stored, by any cache, and that is a
    tenancy requirement rather than a tuning choice. The URL is `/v1/branding` for every tenant and the
    organisation travels in `X-Zinn-Org`, so a stored copy is keyed on nothing that separates one tenant
    from the next. It was `private, max-age=60` until 2026-08-26; `private` bounds a stored copy to one
    browser profile and **does not** bound it to one tenant, and one browser profile is exactly where an
    organisation switch happens. Measured before the change: four organisations, one token, one second
    apart, all four answering with the first one's brand.

    `Vary: X-Zinn-Org, Authorization` is sent as well, so an intermediary that stores despite `no-store`
    still cannot serve one tenant's brand to another.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Brand | Error]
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
) -> Brand | Error | None:
    """The brand this customer's panel renders under.

     The name, logo, colour and links the signed-in customer's dashboard paints itself with — their
    agency's or reseller's if they are white-labelled, otherwise Zinn®'s.

    **Always answers, for every authenticated caller.** An organisation with no brand of its own is not
    a `404`: it receives the platform identity with `is_white_label: false`. A nullable answer would
    make every client invent its own fallback, and the second such client is the leak this feature
    exists to close.

    Resolved by walking **up** the organisation tree to the org that owns the brand, and gated on the
    `white_label` entitlement held by that owner — never by the client reading it, who holds no such
    entitlement and never will.

    ⛔ Not gated on a permission key. This answers *"what does your screen look like?"*, not *"may you
    see this data?"* — the payload is the brand the caller is already looking at. It is still
    authenticated and org-scoped, so one tenant cannot ask what another tenant's panel looks like.

    **`Cache-Control: private, no-store`** — this response is never stored, by any cache, and that is a
    tenancy requirement rather than a tuning choice. The URL is `/v1/branding` for every tenant and the
    organisation travels in `X-Zinn-Org`, so a stored copy is keyed on nothing that separates one tenant
    from the next. It was `private, max-age=60` until 2026-08-26; `private` bounds a stored copy to one
    browser profile and **does not** bound it to one tenant, and one browser profile is exactly where an
    organisation switch happens. Measured before the change: four organisations, one token, one second
    apart, all four answering with the first one's brand.

    `Vary: X-Zinn-Org, Authorization` is sent as well, so an intermediary that stores despite `no-store`
    still cannot serve one tenant's brand to another.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Brand | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Brand | Error]:
    """The brand this customer's panel renders under.

     The name, logo, colour and links the signed-in customer's dashboard paints itself with — their
    agency's or reseller's if they are white-labelled, otherwise Zinn®'s.

    **Always answers, for every authenticated caller.** An organisation with no brand of its own is not
    a `404`: it receives the platform identity with `is_white_label: false`. A nullable answer would
    make every client invent its own fallback, and the second such client is the leak this feature
    exists to close.

    Resolved by walking **up** the organisation tree to the org that owns the brand, and gated on the
    `white_label` entitlement held by that owner — never by the client reading it, who holds no such
    entitlement and never will.

    ⛔ Not gated on a permission key. This answers *"what does your screen look like?"*, not *"may you
    see this data?"* — the payload is the brand the caller is already looking at. It is still
    authenticated and org-scoped, so one tenant cannot ask what another tenant's panel looks like.

    **`Cache-Control: private, no-store`** — this response is never stored, by any cache, and that is a
    tenancy requirement rather than a tuning choice. The URL is `/v1/branding` for every tenant and the
    organisation travels in `X-Zinn-Org`, so a stored copy is keyed on nothing that separates one tenant
    from the next. It was `private, max-age=60` until 2026-08-26; `private` bounds a stored copy to one
    browser profile and **does not** bound it to one tenant, and one browser profile is exactly where an
    organisation switch happens. Measured before the change: four organisations, one token, one second
    apart, all four answering with the first one's brand.

    `Vary: X-Zinn-Org, Authorization` is sent as well, so an intermediary that stores despite `no-store`
    still cannot serve one tenant's brand to another.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Brand | Error]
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
) -> Brand | Error | None:
    """The brand this customer's panel renders under.

     The name, logo, colour and links the signed-in customer's dashboard paints itself with — their
    agency's or reseller's if they are white-labelled, otherwise Zinn®'s.

    **Always answers, for every authenticated caller.** An organisation with no brand of its own is not
    a `404`: it receives the platform identity with `is_white_label: false`. A nullable answer would
    make every client invent its own fallback, and the second such client is the leak this feature
    exists to close.

    Resolved by walking **up** the organisation tree to the org that owns the brand, and gated on the
    `white_label` entitlement held by that owner — never by the client reading it, who holds no such
    entitlement and never will.

    ⛔ Not gated on a permission key. This answers *"what does your screen look like?"*, not *"may you
    see this data?"* — the payload is the brand the caller is already looking at. It is still
    authenticated and org-scoped, so one tenant cannot ask what another tenant's panel looks like.

    **`Cache-Control: private, no-store`** — this response is never stored, by any cache, and that is a
    tenancy requirement rather than a tuning choice. The URL is `/v1/branding` for every tenant and the
    organisation travels in `X-Zinn-Org`, so a stored copy is keyed on nothing that separates one tenant
    from the next. It was `private, max-age=60` until 2026-08-26; `private` bounds a stored copy to one
    browser profile and **does not** bound it to one tenant, and one browser profile is exactly where an
    organisation switch happens. Measured before the change: four organisations, one token, one second
    apart, all four answering with the first one's brand.

    `Vary: X-Zinn-Org, Authorization` is sent as well, so an intermediary that stores despite `no-store`
    still cannot serve one tenant's brand to another.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Brand | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
