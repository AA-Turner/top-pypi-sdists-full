from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_panel_session import PartnerPanelSession
from ...models.partner_panel_session_request import PartnerPanelSessionRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerPanelSessionRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/panel-sessions".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerPanelSession | None:
    if response.status_code == 201:
        response_201 = PartnerPanelSession.from_dict(response.json())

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
) -> Response[Error | PartnerPanelSession]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerPanelSessionRequest | Unset = UNSET,
) -> Response[Error | PartnerPanelSession]:
    """One-click sign-in to your customer's own control panel.

     Returns a URL that signs the customer straight into their own control panel — send their browser
    there at once. The single-use ticket rides in the URL fragment (never in a server log) and must be
    redeemed within 300 seconds; the session lasts one hour, is confined to the customer's organization,
    and can be ended at any time. With `site_id` the session opens on that site. The dashboard presents
    it as the customer's own sign-in ("Signed in from" the partner's name), never as a staff session.
    Audited as `partner.panel_session.issued` (the URL is never audited). Only for a customer whose
    organization YOU created (`created_org`): one who linked an account they already had is `422`
    `not_delegable`. `409` `no_account_holder` until the customer has accepted their invitation (see
    `panel-access`, `panel-invite`). An unknown customer, or a `site_id` outside their organization, is
    `404`. `503` when sign-in grants are not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerPanelSessionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelSession]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerPanelSessionRequest | Unset = UNSET,
) -> Error | PartnerPanelSession | None:
    """One-click sign-in to your customer's own control panel.

     Returns a URL that signs the customer straight into their own control panel — send their browser
    there at once. The single-use ticket rides in the URL fragment (never in a server log) and must be
    redeemed within 300 seconds; the session lasts one hour, is confined to the customer's organization,
    and can be ended at any time. With `site_id` the session opens on that site. The dashboard presents
    it as the customer's own sign-in ("Signed in from" the partner's name), never as a staff session.
    Audited as `partner.panel_session.issued` (the URL is never audited). Only for a customer whose
    organization YOU created (`created_org`): one who linked an account they already had is `422`
    `not_delegable`. `409` `no_account_holder` until the customer has accepted their invitation (see
    `panel-access`, `panel-invite`). An unknown customer, or a `site_id` outside their organization, is
    `404`. `503` when sign-in grants are not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerPanelSessionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelSession
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerPanelSessionRequest | Unset = UNSET,
) -> Response[Error | PartnerPanelSession]:
    """One-click sign-in to your customer's own control panel.

     Returns a URL that signs the customer straight into their own control panel — send their browser
    there at once. The single-use ticket rides in the URL fragment (never in a server log) and must be
    redeemed within 300 seconds; the session lasts one hour, is confined to the customer's organization,
    and can be ended at any time. With `site_id` the session opens on that site. The dashboard presents
    it as the customer's own sign-in ("Signed in from" the partner's name), never as a staff session.
    Audited as `partner.panel_session.issued` (the URL is never audited). Only for a customer whose
    organization YOU created (`created_org`): one who linked an account they already had is `422`
    `not_delegable`. `409` `no_account_holder` until the customer has accepted their invitation (see
    `panel-access`, `panel-invite`). An unknown customer, or a `site_id` outside their organization, is
    `404`. `503` when sign-in grants are not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerPanelSessionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelSession]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerPanelSessionRequest | Unset = UNSET,
) -> Error | PartnerPanelSession | None:
    """One-click sign-in to your customer's own control panel.

     Returns a URL that signs the customer straight into their own control panel — send their browser
    there at once. The single-use ticket rides in the URL fragment (never in a server log) and must be
    redeemed within 300 seconds; the session lasts one hour, is confined to the customer's organization,
    and can be ended at any time. With `site_id` the session opens on that site. The dashboard presents
    it as the customer's own sign-in ("Signed in from" the partner's name), never as a staff session.
    Audited as `partner.panel_session.issued` (the URL is never audited). Only for a customer whose
    organization YOU created (`created_org`): one who linked an account they already had is `422`
    `not_delegable`. `409` `no_account_holder` until the customer has accepted their invitation (see
    `panel-access`, `panel-invite`). An unknown customer, or a `site_id` outside their organization, is
    `404`. `503` when sign-in grants are not configured. Requires `partner.domains`.

    Args:
        external_id (str):
        body (PartnerPanelSessionRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelSession
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
        )
    ).parsed
