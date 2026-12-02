from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sla_policy import SlaPolicy
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sla/policy",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SlaPolicy | None:
    if response.status_code == 200:
        response_200 = SlaPolicy.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SlaPolicy]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SlaPolicy]:
    """The published uptime commitment and its service-credit ladder.

     The figure we stand behind, the credit owed at each tier, the exclusions and the claim window —
    **rendered from `engine/engine/sla/policy.py` and never retyped**. ⛔ Clients must interpolate these
    values into their own copy rather than writing "99.9%" into a locale catalogue: a figure translated
    into 58 languages cannot be grepped for and cannot be changed (`CLAUDE.md` §2.45).
    `min_coverage_percent` is the share of a month we must have measured before a reading adjudicates;
    below it the month is `unadjudicable` and the customer's claimed tier stands.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaPolicy]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SlaPolicy | None:
    """The published uptime commitment and its service-credit ladder.

     The figure we stand behind, the credit owed at each tier, the exclusions and the claim window —
    **rendered from `engine/engine/sla/policy.py` and never retyped**. ⛔ Clients must interpolate these
    values into their own copy rather than writing "99.9%" into a locale catalogue: a figure translated
    into 58 languages cannot be grepped for and cannot be changed (`CLAUDE.md` §2.45).
    `min_coverage_percent` is the share of a month we must have measured before a reading adjudicates;
    below it the month is `unadjudicable` and the customer's claimed tier stands.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaPolicy
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SlaPolicy]:
    """The published uptime commitment and its service-credit ladder.

     The figure we stand behind, the credit owed at each tier, the exclusions and the claim window —
    **rendered from `engine/engine/sla/policy.py` and never retyped**. ⛔ Clients must interpolate these
    values into their own copy rather than writing "99.9%" into a locale catalogue: a figure translated
    into 58 languages cannot be grepped for and cannot be changed (`CLAUDE.md` §2.45).
    `min_coverage_percent` is the share of a month we must have measured before a reading adjudicates;
    below it the month is `unadjudicable` and the customer's claimed tier stands.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaPolicy]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SlaPolicy | None:
    """The published uptime commitment and its service-credit ladder.

     The figure we stand behind, the credit owed at each tier, the exclusions and the claim window —
    **rendered from `engine/engine/sla/policy.py` and never retyped**. ⛔ Clients must interpolate these
    values into their own copy rather than writing "99.9%" into a locale catalogue: a figure translated
    into 58 languages cannot be grepped for and cannot be changed (`CLAUDE.md` §2.45).
    `min_coverage_percent` is the share of a month we must have measured before a reading adjudicates;
    below it the month is `unadjudicable` and the customer's claimed tier stands.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaPolicy
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
