from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_mail_recipient_cases_state import ListMailRecipientCasesState
from ...models.mail_recipient_watch import MailRecipientWatch
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListMailRecipientCasesState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/recipient-watch",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailRecipientWatch | None:
    if response.status_code == 200:
        response_200 = MailRecipientWatch.from_dict(response.json())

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
) -> Response[Error | MailRecipientWatch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListMailRecipientCasesState | Unset = UNSET,
) -> Response[Error | MailRecipientWatch]:
    """The form-mail watch — flagged and blocked recipients of website mail (staff).

     Q208 (docs/947 §9). Every recipient our customers' websites mailed past V1's measured thresholds
    (rule `site_flood`: one site, more than `thresholds.site_24h` to one third-party address in 24 h;
    rule `many_sites`: all sites, more than `thresholds.all_sites_24h` to one non-freemail third-party
    address), every domain blocked because it cannot receive mail (`no_mx`) and every recipient staff
    blocked (`manual`), with the evidence kept at each crossing and whether the relay holds the block on
    read-back (`relay_state`). Also the 50 third-party recipients website mail reached most in the last
    24 h, and the reserved patterns the relay always refuses. `state` filters; at most 500 rows, `total`
    counts all. Requires staff + `platform.mail_relay.manage`.

    Args:
        state (ListMailRecipientCasesState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientWatch]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListMailRecipientCasesState | Unset = UNSET,
) -> Error | MailRecipientWatch | None:
    """The form-mail watch — flagged and blocked recipients of website mail (staff).

     Q208 (docs/947 §9). Every recipient our customers' websites mailed past V1's measured thresholds
    (rule `site_flood`: one site, more than `thresholds.site_24h` to one third-party address in 24 h;
    rule `many_sites`: all sites, more than `thresholds.all_sites_24h` to one non-freemail third-party
    address), every domain blocked because it cannot receive mail (`no_mx`) and every recipient staff
    blocked (`manual`), with the evidence kept at each crossing and whether the relay holds the block on
    read-back (`relay_state`). Also the 50 third-party recipients website mail reached most in the last
    24 h, and the reserved patterns the relay always refuses. `state` filters; at most 500 rows, `total`
    counts all. Requires staff + `platform.mail_relay.manage`.

    Args:
        state (ListMailRecipientCasesState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientWatch
    """

    return sync_detailed(
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListMailRecipientCasesState | Unset = UNSET,
) -> Response[Error | MailRecipientWatch]:
    """The form-mail watch — flagged and blocked recipients of website mail (staff).

     Q208 (docs/947 §9). Every recipient our customers' websites mailed past V1's measured thresholds
    (rule `site_flood`: one site, more than `thresholds.site_24h` to one third-party address in 24 h;
    rule `many_sites`: all sites, more than `thresholds.all_sites_24h` to one non-freemail third-party
    address), every domain blocked because it cannot receive mail (`no_mx`) and every recipient staff
    blocked (`manual`), with the evidence kept at each crossing and whether the relay holds the block on
    read-back (`relay_state`). Also the 50 third-party recipients website mail reached most in the last
    24 h, and the reserved patterns the relay always refuses. `state` filters; at most 500 rows, `total`
    counts all. Requires staff + `platform.mail_relay.manage`.

    Args:
        state (ListMailRecipientCasesState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailRecipientWatch]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListMailRecipientCasesState | Unset = UNSET,
) -> Error | MailRecipientWatch | None:
    """The form-mail watch — flagged and blocked recipients of website mail (staff).

     Q208 (docs/947 §9). Every recipient our customers' websites mailed past V1's measured thresholds
    (rule `site_flood`: one site, more than `thresholds.site_24h` to one third-party address in 24 h;
    rule `many_sites`: all sites, more than `thresholds.all_sites_24h` to one non-freemail third-party
    address), every domain blocked because it cannot receive mail (`no_mx`) and every recipient staff
    blocked (`manual`), with the evidence kept at each crossing and whether the relay holds the block on
    read-back (`relay_state`). Also the 50 third-party recipients website mail reached most in the last
    24 h, and the reserved patterns the relay always refuses. `state` filters; at most 500 rows, `total`
    counts all. Requires staff + `platform.mail_relay.manage`.

    Args:
        state (ListMailRecipientCasesState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailRecipientWatch
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
        )
    ).parsed
