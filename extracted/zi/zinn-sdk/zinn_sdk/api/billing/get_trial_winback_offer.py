from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.trial_winback_offer_envelope import TrialWinbackOfferEnvelope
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
        "url": "/v1/trials/winback",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TrialWinbackOfferEnvelope | None:
    if response.status_code == 200:
        response_200 = TrialWinbackOfferEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TrialWinbackOfferEnvelope]:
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
) -> Response[Error | TrialWinbackOfferEnvelope]:
    """The one-time 7-day extension this account may take on its ended free trial, or null.

     s1014 L55 (docs/20 §5.6). ⚖️ Owner 2026-10-16: an ended free trial may take 7 more days, ONCE PER
    PERSON, EVER, across every product line. `offer` is `null` unless all hold: the `trial_winback`
    lifecycle sequence is switched on in admin; the account's latest trial ended (expired) within the
    last 30 days; nobody on the account has taken the extension before (the person is a keyed hash of
    their e-mail, so a second account does not get a second one); the account is in good standing for
    marketing; no plan or running trial on that line; and neither the abuse guard (an active ban, or any
    fingerprint matching one) nor the trial guard (a block or a flag for that line) objects — when
    either cannot answer, there is no offer.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialWinbackOfferEnvelope]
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
) -> Error | TrialWinbackOfferEnvelope | None:
    """The one-time 7-day extension this account may take on its ended free trial, or null.

     s1014 L55 (docs/20 §5.6). ⚖️ Owner 2026-10-16: an ended free trial may take 7 more days, ONCE PER
    PERSON, EVER, across every product line. `offer` is `null` unless all hold: the `trial_winback`
    lifecycle sequence is switched on in admin; the account's latest trial ended (expired) within the
    last 30 days; nobody on the account has taken the extension before (the person is a keyed hash of
    their e-mail, so a second account does not get a second one); the account is in good standing for
    marketing; no plan or running trial on that line; and neither the abuse guard (an active ban, or any
    fingerprint matching one) nor the trial guard (a block or a flag for that line) objects — when
    either cannot answer, there is no offer.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialWinbackOfferEnvelope
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | TrialWinbackOfferEnvelope]:
    """The one-time 7-day extension this account may take on its ended free trial, or null.

     s1014 L55 (docs/20 §5.6). ⚖️ Owner 2026-10-16: an ended free trial may take 7 more days, ONCE PER
    PERSON, EVER, across every product line. `offer` is `null` unless all hold: the `trial_winback`
    lifecycle sequence is switched on in admin; the account's latest trial ended (expired) within the
    last 30 days; nobody on the account has taken the extension before (the person is a keyed hash of
    their e-mail, so a second account does not get a second one); the account is in good standing for
    marketing; no plan or running trial on that line; and neither the abuse guard (an active ban, or any
    fingerprint matching one) nor the trial guard (a block or a flag for that line) objects — when
    either cannot answer, there is no offer.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TrialWinbackOfferEnvelope]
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
) -> Error | TrialWinbackOfferEnvelope | None:
    """The one-time 7-day extension this account may take on its ended free trial, or null.

     s1014 L55 (docs/20 §5.6). ⚖️ Owner 2026-10-16: an ended free trial may take 7 more days, ONCE PER
    PERSON, EVER, across every product line. `offer` is `null` unless all hold: the `trial_winback`
    lifecycle sequence is switched on in admin; the account's latest trial ended (expired) within the
    last 30 days; nobody on the account has taken the extension before (the person is a keyed hash of
    their e-mail, so a second account does not get a second one); the account is in good standing for
    marketing; no plan or running trial on that line; and neither the abuse guard (an active ban, or any
    fingerprint matching one) nor the trial guard (a block or a flag for that line) objects — when
    either cannot answer, there is no offer.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TrialWinbackOfferEnvelope
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
