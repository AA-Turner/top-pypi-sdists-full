from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_panel_access import PartnerPanelAccess
from ...types import Response


def _get_kwargs(
    external_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/panel-access".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerPanelAccess | None:
    if response.status_code == 200:
        response_200 = PartnerPanelAccess.from_dict(response.json())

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
) -> Response[Error | PartnerPanelAccess]:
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
) -> Response[Error | PartnerPanelAccess]:
    """Whether your customer can sign in to their control panel yet.

     Read-only. `member` is true once a user with the e-mail the customer is linked with belongs to the
    customer's organization. `invitation` is the newest control-panel invitation for that e-mail
    (`expired` when a pending one has passed its `expires_at`), or null when none was ever sent — send
    `panel-invite`. `panel_url` is the address the customer bookmarks. Requires `partner.domains`; an
    unknown or inactive customer is 404. Not audited (it changes nothing).

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelAccess]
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
) -> Error | PartnerPanelAccess | None:
    """Whether your customer can sign in to their control panel yet.

     Read-only. `member` is true once a user with the e-mail the customer is linked with belongs to the
    customer's organization. `invitation` is the newest control-panel invitation for that e-mail
    (`expired` when a pending one has passed its `expires_at`), or null when none was ever sent — send
    `panel-invite`. `panel_url` is the address the customer bookmarks. Requires `partner.domains`; an
    unknown or inactive customer is 404. Not audited (it changes nothing).

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelAccess
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerPanelAccess]:
    """Whether your customer can sign in to their control panel yet.

     Read-only. `member` is true once a user with the e-mail the customer is linked with belongs to the
    customer's organization. `invitation` is the newest control-panel invitation for that e-mail
    (`expired` when a pending one has passed its `expires_at`), or null when none was ever sent — send
    `panel-invite`. `panel_url` is the address the customer bookmarks. Requires `partner.domains`; an
    unknown or inactive customer is 404. Not audited (it changes nothing).

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerPanelAccess]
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
) -> Error | PartnerPanelAccess | None:
    """Whether your customer can sign in to their control panel yet.

     Read-only. `member` is true once a user with the e-mail the customer is linked with belongs to the
    customer's organization. `invitation` is the newest control-panel invitation for that e-mail
    (`expired` when a pending one has passed its `expires_at`), or null when none was ever sent — send
    `panel-invite`. `panel_url` is the address the customer bookmarks. Requires `partner.domains`; an
    unknown or inactive customer is 404. Not audited (it changes nothing).

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerPanelAccess
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
        )
    ).parsed
