from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_panel_invite import PartnerPanelInvite
from ...types import Response


def _get_kwargs(
    external_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/panel-invite".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerPanelInvite | None:
    if response.status_code == 200:
        response_200 = PartnerPanelInvite.from_dict(response.json())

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
) -> Response[Error | PartnerPanelInvite]:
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
) -> Response[Error | PartnerPanelInvite]:
    """Give your customer a way into their own control panel.

     Invites the e-mail address the customer is linked with to their organization as its owner, and
    returns `accept_url` — send it in your own message. They sign in or sign up with that address and
    land in their panel; the verified e-mail is the authorisation, so the link is not a secret. A
    customer who already belongs to the organization gets `status: already_member` and the panel
    address. Repeating the call returns the same pending invitation. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelInvite]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerPanelInvite | None:
    """Give your customer a way into their own control panel.

     Invites the e-mail address the customer is linked with to their organization as its owner, and
    returns `accept_url` — send it in your own message. They sign in or sign up with that address and
    land in their panel; the verified e-mail is the authorisation, so the link is not a secret. A
    customer who already belongs to the organization gets `status: already_member` and the panel
    address. Repeating the call returns the same pending invitation. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelInvite
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerPanelInvite]:
    """Give your customer a way into their own control panel.

     Invites the e-mail address the customer is linked with to their organization as its owner, and
    returns `accept_url` — send it in your own message. They sign in or sign up with that address and
    land in their panel; the verified e-mail is the authorisation, so the link is not a secret. A
    customer who already belongs to the organization gets `status: already_member` and the panel
    address. Repeating the call returns the same pending invitation. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelInvite]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerPanelInvite | None:
    """Give your customer a way into their own control panel.

     Invites the e-mail address the customer is linked with to their organization as its owner, and
    returns `accept_url` — send it in your own message. They sign in or sign up with that address and
    land in their panel; the verified e-mail is the authorisation, so the link is not a secret. A
    customer who already belongs to the organization gets `status: already_member` and the panel
    address. Repeating the call returns the same pending invitation. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelInvite
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
        )
    ).parsed
