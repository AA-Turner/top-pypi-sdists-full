from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_google_changes import AdsGoogleChanges
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/google-changes".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsGoogleChanges | Error | None:
    if response.status_code == 200:
        response_200 = AdsGoogleChanges.from_dict(response.json())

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
) -> Response[AdsGoogleChanges | Error]:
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
) -> Response[AdsGoogleChanges | Error]:
    """Changes Google made in this account by itself, judged against the customer's rules (za-194).

     Gated on `ads.view`. The last 30 days of changes the account's change history says GOOGLE made
    (docs/1006 §Google's own changes): `actor` is `auto_apply` (an auto-applied recommendation),
    `recommendation` (applied from Google's recommendations or its assistant) or `google` (a Google
    tool). Read once a day by the audit and stored — never a network call in the request. Each carries
    the `action_class` our own modes put that kind of write in and a `verdict`: `breaks_rule` (the
    customer set that class to off), `needs_approval` (Google skipped their approve-first), `risky`
    (within an auto class but a risky kind — see `reasons`: `budget_raised`, `broad_match_added`,
    `bidding_changed`, `ad_written`, `removed`) or `within_rules`. `undoable` says whether `…/undo` can
    put it back; `undo` is the approve-first change that does, once asked. `auto_apply` lists the
    account's auto-apply types as last read, `risky` ones first. A connection on any other network is
    not found here (these are Google's own changes only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsGoogleChanges | Error]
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
) -> AdsGoogleChanges | Error | None:
    """Changes Google made in this account by itself, judged against the customer's rules (za-194).

     Gated on `ads.view`. The last 30 days of changes the account's change history says GOOGLE made
    (docs/1006 §Google's own changes): `actor` is `auto_apply` (an auto-applied recommendation),
    `recommendation` (applied from Google's recommendations or its assistant) or `google` (a Google
    tool). Read once a day by the audit and stored — never a network call in the request. Each carries
    the `action_class` our own modes put that kind of write in and a `verdict`: `breaks_rule` (the
    customer set that class to off), `needs_approval` (Google skipped their approve-first), `risky`
    (within an auto class but a risky kind — see `reasons`: `budget_raised`, `broad_match_added`,
    `bidding_changed`, `ad_written`, `removed`) or `within_rules`. `undoable` says whether `…/undo` can
    put it back; `undo` is the approve-first change that does, once asked. `auto_apply` lists the
    account's auto-apply types as last read, `risky` ones first. A connection on any other network is
    not found here (these are Google's own changes only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsGoogleChanges | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsGoogleChanges | Error]:
    """Changes Google made in this account by itself, judged against the customer's rules (za-194).

     Gated on `ads.view`. The last 30 days of changes the account's change history says GOOGLE made
    (docs/1006 §Google's own changes): `actor` is `auto_apply` (an auto-applied recommendation),
    `recommendation` (applied from Google's recommendations or its assistant) or `google` (a Google
    tool). Read once a day by the audit and stored — never a network call in the request. Each carries
    the `action_class` our own modes put that kind of write in and a `verdict`: `breaks_rule` (the
    customer set that class to off), `needs_approval` (Google skipped their approve-first), `risky`
    (within an auto class but a risky kind — see `reasons`: `budget_raised`, `broad_match_added`,
    `bidding_changed`, `ad_written`, `removed`) or `within_rules`. `undoable` says whether `…/undo` can
    put it back; `undo` is the approve-first change that does, once asked. `auto_apply` lists the
    account's auto-apply types as last read, `risky` ones first. A connection on any other network is
    not found here (these are Google's own changes only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsGoogleChanges | Error]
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
) -> AdsGoogleChanges | Error | None:
    """Changes Google made in this account by itself, judged against the customer's rules (za-194).

     Gated on `ads.view`. The last 30 days of changes the account's change history says GOOGLE made
    (docs/1006 §Google's own changes): `actor` is `auto_apply` (an auto-applied recommendation),
    `recommendation` (applied from Google's recommendations or its assistant) or `google` (a Google
    tool). Read once a day by the audit and stored — never a network call in the request. Each carries
    the `action_class` our own modes put that kind of write in and a `verdict`: `breaks_rule` (the
    customer set that class to off), `needs_approval` (Google skipped their approve-first), `risky`
    (within an auto class but a risky kind — see `reasons`: `budget_raised`, `broad_match_added`,
    `bidding_changed`, `ad_written`, `removed`) or `within_rules`. `undoable` says whether `…/undo` can
    put it back; `undo` is the approve-first change that does, once asked. `auto_apply` lists the
    account's auto-apply types as last read, `risky` ones first. A connection on any other network is
    not found here (these are Google's own changes only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsGoogleChanges | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
