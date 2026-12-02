from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.holder_verification_list import HolderVerificationList
from ...models.list_partner_holder_verifications_state import ListPartnerHolderVerificationsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    state: ListPartnerHolderVerificationsState | Unset = ListPartnerHolderVerificationsState.OPEN,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/holder-verifications".format(
            external_id=quote(str(external_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerificationList | None:
    if response.status_code == 200:
        response_200 = HolderVerificationList.from_dict(response.json())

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
) -> Response[Error | HolderVerificationList]:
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
    state: ListPartnerHolderVerificationsState | Unset = ListPartnerHolderVerificationsState.OPEN,
) -> Response[Error | HolderVerificationList]:
    """Your customer's nic.at holder verifications.

     The same cases the customer sees in their dashboard (see `listHolderVerifications`). You also
    receive every step as `domain.holder_verification.*` events on your webhook and
    `/v1/partner/events`. Requires `partner.domains`.

    Args:
        external_id (str):
        state (ListPartnerHolderVerificationsState | Unset):  Default:
            ListPartnerHolderVerificationsState.OPEN.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationList]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    state: ListPartnerHolderVerificationsState | Unset = ListPartnerHolderVerificationsState.OPEN,
) -> Error | HolderVerificationList | None:
    """Your customer's nic.at holder verifications.

     The same cases the customer sees in their dashboard (see `listHolderVerifications`). You also
    receive every step as `domain.holder_verification.*` events on your webhook and
    `/v1/partner/events`. Requires `partner.domains`.

    Args:
        external_id (str):
        state (ListPartnerHolderVerificationsState | Unset):  Default:
            ListPartnerHolderVerificationsState.OPEN.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationList
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    state: ListPartnerHolderVerificationsState | Unset = ListPartnerHolderVerificationsState.OPEN,
) -> Response[Error | HolderVerificationList]:
    """Your customer's nic.at holder verifications.

     The same cases the customer sees in their dashboard (see `listHolderVerifications`). You also
    receive every step as `domain.holder_verification.*` events on your webhook and
    `/v1/partner/events`. Requires `partner.domains`.

    Args:
        external_id (str):
        state (ListPartnerHolderVerificationsState | Unset):  Default:
            ListPartnerHolderVerificationsState.OPEN.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerificationList]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    state: ListPartnerHolderVerificationsState | Unset = ListPartnerHolderVerificationsState.OPEN,
) -> Error | HolderVerificationList | None:
    """Your customer's nic.at holder verifications.

     The same cases the customer sees in their dashboard (see `listHolderVerifications`). You also
    receive every step as `domain.holder_verification.*` events on your webhook and
    `/v1/partner/events`. Requires `partner.domains`.

    Args:
        external_id (str):
        state (ListPartnerHolderVerificationsState | Unset):  Default:
            ListPartnerHolderVerificationsState.OPEN.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerificationList
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            state=state,
        )
    ).parsed
