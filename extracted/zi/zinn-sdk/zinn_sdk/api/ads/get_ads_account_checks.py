from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_account_checks import AdsAccountChecks
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/account-checks".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAccountChecks | Error | None:
    if response.status_code == 200:
        response_200 = AdsAccountChecks.from_dict(response.json())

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
) -> Response[AdsAccountChecks | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsAccountChecks | Error]:
    """The house checks on this account, in figures (za-82, za-83, za-88, za-89).

     Gated on `ads.view`. What the daily audit's house checks concluded on the caller's own connection
    (docs/1006 §55), read from the rows it stored — never a network call in the request. `maturity`
    (za-82): the account's conversion rate as a Bayesian estimate (a prior of `prior_clicks` clicks at
    `prior_rate`, updated with the account's own ad-group clicks and conversions over `window_days`) and
    `clicks_needed`, the clicks a search term or keyword needs before "no conversion" is judged.
    `shared_budgets` (za-83): campaigns moved off a shared budget in the last `window_days` days
    (`moved`), shared budgets waiting for one click with automatic changes off (`waiting`, each with its
    `suggestion_id` on the findings list), and campaigns Google refused to move (`refused`).
    `recommendations` (za-88): Google's recommendations as our rules reviewed them — `ignored`
    (dismissed at Google), `part` (our own version is written instead), `owner` (the customer's to
    decide), `accepted`. `self_audit` (za-89): what the automatic changes of the last 28 days did — the
    audit's own negatives and what those searches cost before and since, each keyword it added and its
    figures since, and the changes the collision check refused this week. Money is micros of `currency`;
    conversions are thousandths.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountChecks | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsAccountChecks | Error | None:
    """The house checks on this account, in figures (za-82, za-83, za-88, za-89).

     Gated on `ads.view`. What the daily audit's house checks concluded on the caller's own connection
    (docs/1006 §55), read from the rows it stored — never a network call in the request. `maturity`
    (za-82): the account's conversion rate as a Bayesian estimate (a prior of `prior_clicks` clicks at
    `prior_rate`, updated with the account's own ad-group clicks and conversions over `window_days`) and
    `clicks_needed`, the clicks a search term or keyword needs before "no conversion" is judged.
    `shared_budgets` (za-83): campaigns moved off a shared budget in the last `window_days` days
    (`moved`), shared budgets waiting for one click with automatic changes off (`waiting`, each with its
    `suggestion_id` on the findings list), and campaigns Google refused to move (`refused`).
    `recommendations` (za-88): Google's recommendations as our rules reviewed them — `ignored`
    (dismissed at Google), `part` (our own version is written instead), `owner` (the customer's to
    decide), `accepted`. `self_audit` (za-89): what the automatic changes of the last 28 days did — the
    audit's own negatives and what those searches cost before and since, each keyword it added and its
    figures since, and the changes the collision check refused this week. Money is micros of `currency`;
    conversions are thousandths.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountChecks | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsAccountChecks | Error]:
    """The house checks on this account, in figures (za-82, za-83, za-88, za-89).

     Gated on `ads.view`. What the daily audit's house checks concluded on the caller's own connection
    (docs/1006 §55), read from the rows it stored — never a network call in the request. `maturity`
    (za-82): the account's conversion rate as a Bayesian estimate (a prior of `prior_clicks` clicks at
    `prior_rate`, updated with the account's own ad-group clicks and conversions over `window_days`) and
    `clicks_needed`, the clicks a search term or keyword needs before "no conversion" is judged.
    `shared_budgets` (za-83): campaigns moved off a shared budget in the last `window_days` days
    (`moved`), shared budgets waiting for one click with automatic changes off (`waiting`, each with its
    `suggestion_id` on the findings list), and campaigns Google refused to move (`refused`).
    `recommendations` (za-88): Google's recommendations as our rules reviewed them — `ignored`
    (dismissed at Google), `part` (our own version is written instead), `owner` (the customer's to
    decide), `accepted`. `self_audit` (za-89): what the automatic changes of the last 28 days did — the
    audit's own negatives and what those searches cost before and since, each keyword it added and its
    figures since, and the changes the collision check refused this week. Money is micros of `currency`;
    conversions are thousandths.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountChecks | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsAccountChecks | Error | None:
    """The house checks on this account, in figures (za-82, za-83, za-88, za-89).

     Gated on `ads.view`. What the daily audit's house checks concluded on the caller's own connection
    (docs/1006 §55), read from the rows it stored — never a network call in the request. `maturity`
    (za-82): the account's conversion rate as a Bayesian estimate (a prior of `prior_clicks` clicks at
    `prior_rate`, updated with the account's own ad-group clicks and conversions over `window_days`) and
    `clicks_needed`, the clicks a search term or keyword needs before "no conversion" is judged.
    `shared_budgets` (za-83): campaigns moved off a shared budget in the last `window_days` days
    (`moved`), shared budgets waiting for one click with automatic changes off (`waiting`, each with its
    `suggestion_id` on the findings list), and campaigns Google refused to move (`refused`).
    `recommendations` (za-88): Google's recommendations as our rules reviewed them — `ignored`
    (dismissed at Google), `part` (our own version is written instead), `owner` (the customer's to
    decide), `accepted`. `self_audit` (za-89): what the automatic changes of the last 28 days did — the
    audit's own negatives and what those searches cost before and since, each keyword it added and its
    figures since, and the changes the collision check refused this week. Money is micros of `currency`;
    conversions are thousandths.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountChecks | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
