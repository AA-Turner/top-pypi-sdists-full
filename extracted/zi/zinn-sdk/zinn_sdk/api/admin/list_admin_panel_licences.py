from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_panel_licence_list import AdminPanelLicenceList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/panel-licences",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPanelLicenceList | Error | None:
    if response.status_code == 200:
        response_200 = AdminPanelLicenceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminPanelLicenceList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPanelLicenceList | Error]:
    """Every control-panel licence any customer holds (staff).

     The staff view of what has been sold on the Plesk surface: which orgs hold a licence, which machine
    it is bound to, and — the reason this endpoint exists — which ones are `failed` or `suspended`.

    ⛔⛔ `panels_panellicence` is RLS-protected with `FORCE ROW LEVEL SECURITY`, so the same query on an
    ordinary request connection returns **zero rows and looks like good news**. This endpoint reads on
    the privileged bootstrap connection, and every response carries `summary.scanned` taken from the
    same query that produced `data` — so a client can tell "nothing is stuck" from "I could not see".
    Never render a zero from this surface without checking `scanned`.

    Read-only: every mutation on this surface spends a customer's money, and already exists on the
    customer endpoints where that authority belongs. Unpaginated on purpose — bounded by licences sold,
    not by the site estate. Requires staff + `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelLicenceList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPanelLicenceList | Error | None:
    """Every control-panel licence any customer holds (staff).

     The staff view of what has been sold on the Plesk surface: which orgs hold a licence, which machine
    it is bound to, and — the reason this endpoint exists — which ones are `failed` or `suspended`.

    ⛔⛔ `panels_panellicence` is RLS-protected with `FORCE ROW LEVEL SECURITY`, so the same query on an
    ordinary request connection returns **zero rows and looks like good news**. This endpoint reads on
    the privileged bootstrap connection, and every response carries `summary.scanned` taken from the
    same query that produced `data` — so a client can tell "nothing is stuck" from "I could not see".
    Never render a zero from this surface without checking `scanned`.

    Read-only: every mutation on this surface spends a customer's money, and already exists on the
    customer endpoints where that authority belongs. Unpaginated on purpose — bounded by licences sold,
    not by the site estate. Requires staff + `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelLicenceList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPanelLicenceList | Error]:
    """Every control-panel licence any customer holds (staff).

     The staff view of what has been sold on the Plesk surface: which orgs hold a licence, which machine
    it is bound to, and — the reason this endpoint exists — which ones are `failed` or `suspended`.

    ⛔⛔ `panels_panellicence` is RLS-protected with `FORCE ROW LEVEL SECURITY`, so the same query on an
    ordinary request connection returns **zero rows and looks like good news**. This endpoint reads on
    the privileged bootstrap connection, and every response carries `summary.scanned` taken from the
    same query that produced `data` — so a client can tell "nothing is stuck" from "I could not see".
    Never render a zero from this surface without checking `scanned`.

    Read-only: every mutation on this surface spends a customer's money, and already exists on the
    customer endpoints where that authority belongs. Unpaginated on purpose — bounded by licences sold,
    not by the site estate. Requires staff + `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPanelLicenceList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminPanelLicenceList | Error | None:
    """Every control-panel licence any customer holds (staff).

     The staff view of what has been sold on the Plesk surface: which orgs hold a licence, which machine
    it is bound to, and — the reason this endpoint exists — which ones are `failed` or `suspended`.

    ⛔⛔ `panels_panellicence` is RLS-protected with `FORCE ROW LEVEL SECURITY`, so the same query on an
    ordinary request connection returns **zero rows and looks like good news**. This endpoint reads on
    the privileged bootstrap connection, and every response carries `summary.scanned` taken from the
    same query that produced `data` — so a client can tell "nothing is stuck" from "I could not see".
    Never render a zero from this surface without checking `scanned`.

    Read-only: every mutation on this surface spends a customer's money, and already exists on the
    customer endpoints where that authority belongs. Unpaginated on purpose — bounded by licences sold,
    not by the site estate. Requires staff + `customer.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPanelLicenceList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
