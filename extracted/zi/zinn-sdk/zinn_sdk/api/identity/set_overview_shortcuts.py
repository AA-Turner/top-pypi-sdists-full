from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.overview_shortcuts import OverviewShortcuts
from ...models.set_overview_shortcuts_body import SetOverviewShortcutsBody
from ...types import Response


def _get_kwargs(
    *,
    body: SetOverviewShortcutsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/me/overview-shortcuts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OverviewShortcuts | None:
    if response.status_code == 200:
        response_200 = OverviewShortcuts.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OverviewShortcuts]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetOverviewShortcutsBody,
) -> Response[Error | OverviewShortcuts]:
    """Replace this person's Overview shortcut cards.

     Replaces the whole list. ⛔ `PUT` rather than `PATCH`, and the verb is load-bearing: the ORDER is the
    preference, so a merge semantic could not express "move the third card above the first". Idempotent
    by construction, so it takes no `Idempotency-Key`.

    An empty list is accepted and is a real choice — it clears the strip and stops the presets coming
    back. Duplicate ids are REFUSED rather than de-duplicated: two cards for one section is a client
    bug, and repairing it quietly would leave the customer with one fewer card than they dragged in and
    nothing to read about why.

    Args:
        body (SetOverviewShortcutsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OverviewShortcuts]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SetOverviewShortcutsBody,
) -> Error | OverviewShortcuts | None:
    """Replace this person's Overview shortcut cards.

     Replaces the whole list. ⛔ `PUT` rather than `PATCH`, and the verb is load-bearing: the ORDER is the
    preference, so a merge semantic could not express "move the third card above the first". Idempotent
    by construction, so it takes no `Idempotency-Key`.

    An empty list is accepted and is a real choice — it clears the strip and stops the presets coming
    back. Duplicate ids are REFUSED rather than de-duplicated: two cards for one section is a client
    bug, and repairing it quietly would leave the customer with one fewer card than they dragged in and
    nothing to read about why.

    Args:
        body (SetOverviewShortcutsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OverviewShortcuts
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SetOverviewShortcutsBody,
) -> Response[Error | OverviewShortcuts]:
    """Replace this person's Overview shortcut cards.

     Replaces the whole list. ⛔ `PUT` rather than `PATCH`, and the verb is load-bearing: the ORDER is the
    preference, so a merge semantic could not express "move the third card above the first". Idempotent
    by construction, so it takes no `Idempotency-Key`.

    An empty list is accepted and is a real choice — it clears the strip and stops the presets coming
    back. Duplicate ids are REFUSED rather than de-duplicated: two cards for one section is a client
    bug, and repairing it quietly would leave the customer with one fewer card than they dragged in and
    nothing to read about why.

    Args:
        body (SetOverviewShortcutsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OverviewShortcuts]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SetOverviewShortcutsBody,
) -> Error | OverviewShortcuts | None:
    """Replace this person's Overview shortcut cards.

     Replaces the whole list. ⛔ `PUT` rather than `PATCH`, and the verb is load-bearing: the ORDER is the
    preference, so a merge semantic could not express "move the third card above the first". Idempotent
    by construction, so it takes no `Idempotency-Key`.

    An empty list is accepted and is a real choice — it clears the strip and stops the presets coming
    back. Duplicate ids are REFUSED rather than de-duplicated: two cards for one section is a client
    bug, and repairing it quietly would leave the customer with one fewer card than they dragged in and
    nothing to read about why.

    Args:
        body (SetOverviewShortcutsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OverviewShortcuts
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
