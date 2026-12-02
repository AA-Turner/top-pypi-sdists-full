from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_brand import ResellerBrand
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/orgs/{org_id}/brand".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ResellerBrand | None:
    if response.status_code == 200:
        response_200 = ResellerBrand.from_dict(response.json())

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
) -> Response[Error | ResellerBrand]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ResellerBrand]:
    """A customer's white-label brand, for staff.

     The brand as the customer authored it, for a staff member editing it on their behalf. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them"* to set the logo, colours, fonts, layout and
    menu. Before this the only door was `PUT /v1/reseller/brand`, which resolves its organisation from
    **direct membership** — and a staff member is a member of the staff org and of nothing else, so
    *"us"* had no way in.

    ⛔ Keyed on the **organisation**, not on a reseller programme: an agency plan carries `white_label`
    and has no programme row, and the ask names agencies as well as resellers.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ResellerBrand | None:
    """A customer's white-label brand, for staff.

     The brand as the customer authored it, for a staff member editing it on their behalf. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them"* to set the logo, colours, fonts, layout and
    menu. Before this the only door was `PUT /v1/reseller/brand`, which resolves its organisation from
    **direct membership** — and a staff member is a member of the staff org and of nothing else, so
    *"us"* had no way in.

    ⛔ Keyed on the **organisation**, not on a reseller programme: an agency plan carries `white_label`
    and has no programme row, and the ask names agencies as well as resellers.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ResellerBrand]:
    """A customer's white-label brand, for staff.

     The brand as the customer authored it, for a staff member editing it on their behalf. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them"* to set the logo, colours, fonts, layout and
    menu. Before this the only door was `PUT /v1/reseller/brand`, which resolves its organisation from
    **direct membership** — and a staff member is a member of the staff org and of nothing else, so
    *"us"* had no way in.

    ⛔ Keyed on the **organisation**, not on a reseller programme: an agency plan carries `white_label`
    and has no programme row, and the ask names agencies as well as resellers.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerBrand]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ResellerBrand | None:
    """A customer's white-label brand, for staff.

     The brand as the customer authored it, for a staff member editing it on their behalf. Gated on
    `reseller.wholesale.manage`, staff org only.

    ⚖️ Owner ask 2026-09-03: *"ability for us and them"* to set the logo, colours, fonts, layout and
    menu. Before this the only door was `PUT /v1/reseller/brand`, which resolves its organisation from
    **direct membership** — and a staff member is a member of the staff org and of nothing else, so
    *"us"* had no way in.

    ⛔ Keyed on the **organisation**, not on a reseller programme: an agency plan carries `white_label`
    and has no programme row, and the ask names agencies as well as resellers.

    Args:
        org_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerBrand
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
