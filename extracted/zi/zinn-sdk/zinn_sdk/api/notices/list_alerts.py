from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.alert_list import AlertList
from ...models.error import Error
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
        "url": "/v1/alerts",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AlertList | Error | None:
    if response.status_code == 200:
        response_200 = AlertList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AlertList | Error]:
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
) -> Response[AlertList | Error]:
    """Every open alert for this customer, most urgent first.

     docs/87. What the bell in the dashboard header reads. ⚖️ Owner ask 2026-08-26: *"maybe have an
    alerts bit somewhere like the other hosting platfroms do that has like an ! when something is open
    and then a list of them, like in other enterprise apps type of thing."*

    Unions seven sources: the customer's live **notices** (maintenance, DNS drift, a lost delegation, a
    paused posting run, a stranded card, a new PHP build, a certificate lapsing), an **expired or
    expiring stored card**, a **past-due subscription**, **domains** expiring without auto-renew or
    already lapsed, **suspended / restricted / quarantined** sites and orgs, any **supplier** we depend
    on reporting degraded or out, **our own** published open incidents and announced windows, and sites
    with **malware** on them.

    ⛔ The last two are each deliberately distinct from the one before it. `incidents` is not `upstream`
    — that reports a *supplier* being unwell, this reports **Zinn®**, and a customer whose site is slow
    wants the second far more. `security` is not the suspended/restricted/quarantined family — those are
    *enforcement outcomes* and the site is already off, where an infected site inside its grace window
    is still serving and the customer can still act. A site that is both appears in both, and that is
    deliberate: the second alert is the reason for the first.

    ⛔ No permission key — being told your card has expired is not a privilege. Gating it would mean a
    member whose role lacks `org.read` silently never learns their sites are suspended.

    ⛔⛔ **This shipped in the same change that stopped platform notices bannering on every page.**
    Landing that alone would have made maintenance *unreachable* from `/sites` rather than merely
    quieter — a false all-clear with nothing red (§2.44). A banner policy without a bell is not a
    smaller feature, it is a worse one.

    ⛔ The header calls this on every page, so it is seven bounded queries against indexed columns and
    reaches no vendor (§2.16). Every count that could be per-site is a grouped aggregate returning ONE
    row, so an estate with 40,000 suspended or infected sites produces one alert saying so rather than
    40,000.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertList | Error]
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
) -> AlertList | Error | None:
    """Every open alert for this customer, most urgent first.

     docs/87. What the bell in the dashboard header reads. ⚖️ Owner ask 2026-08-26: *"maybe have an
    alerts bit somewhere like the other hosting platfroms do that has like an ! when something is open
    and then a list of them, like in other enterprise apps type of thing."*

    Unions seven sources: the customer's live **notices** (maintenance, DNS drift, a lost delegation, a
    paused posting run, a stranded card, a new PHP build, a certificate lapsing), an **expired or
    expiring stored card**, a **past-due subscription**, **domains** expiring without auto-renew or
    already lapsed, **suspended / restricted / quarantined** sites and orgs, any **supplier** we depend
    on reporting degraded or out, **our own** published open incidents and announced windows, and sites
    with **malware** on them.

    ⛔ The last two are each deliberately distinct from the one before it. `incidents` is not `upstream`
    — that reports a *supplier* being unwell, this reports **Zinn®**, and a customer whose site is slow
    wants the second far more. `security` is not the suspended/restricted/quarantined family — those are
    *enforcement outcomes* and the site is already off, where an infected site inside its grace window
    is still serving and the customer can still act. A site that is both appears in both, and that is
    deliberate: the second alert is the reason for the first.

    ⛔ No permission key — being told your card has expired is not a privilege. Gating it would mean a
    member whose role lacks `org.read` silently never learns their sites are suspended.

    ⛔⛔ **This shipped in the same change that stopped platform notices bannering on every page.**
    Landing that alone would have made maintenance *unreachable* from `/sites` rather than merely
    quieter — a false all-clear with nothing red (§2.44). A banner policy without a bell is not a
    smaller feature, it is a worse one.

    ⛔ The header calls this on every page, so it is seven bounded queries against indexed columns and
    reaches no vendor (§2.16). Every count that could be per-site is a grouped aggregate returning ONE
    row, so an estate with 40,000 suspended or infected sites produces one alert saying so rather than
    40,000.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AlertList | Error]:
    """Every open alert for this customer, most urgent first.

     docs/87. What the bell in the dashboard header reads. ⚖️ Owner ask 2026-08-26: *"maybe have an
    alerts bit somewhere like the other hosting platfroms do that has like an ! when something is open
    and then a list of them, like in other enterprise apps type of thing."*

    Unions seven sources: the customer's live **notices** (maintenance, DNS drift, a lost delegation, a
    paused posting run, a stranded card, a new PHP build, a certificate lapsing), an **expired or
    expiring stored card**, a **past-due subscription**, **domains** expiring without auto-renew or
    already lapsed, **suspended / restricted / quarantined** sites and orgs, any **supplier** we depend
    on reporting degraded or out, **our own** published open incidents and announced windows, and sites
    with **malware** on them.

    ⛔ The last two are each deliberately distinct from the one before it. `incidents` is not `upstream`
    — that reports a *supplier* being unwell, this reports **Zinn®**, and a customer whose site is slow
    wants the second far more. `security` is not the suspended/restricted/quarantined family — those are
    *enforcement outcomes* and the site is already off, where an infected site inside its grace window
    is still serving and the customer can still act. A site that is both appears in both, and that is
    deliberate: the second alert is the reason for the first.

    ⛔ No permission key — being told your card has expired is not a privilege. Gating it would mean a
    member whose role lacks `org.read` silently never learns their sites are suspended.

    ⛔⛔ **This shipped in the same change that stopped platform notices bannering on every page.**
    Landing that alone would have made maintenance *unreachable* from `/sites` rather than merely
    quieter — a false all-clear with nothing red (§2.44). A banner policy without a bell is not a
    smaller feature, it is a worse one.

    ⛔ The header calls this on every page, so it is seven bounded queries against indexed columns and
    reaches no vendor (§2.16). Every count that could be per-site is a grouped aggregate returning ONE
    row, so an estate with 40,000 suspended or infected sites produces one alert saying so rather than
    40,000.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AlertList | Error]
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
) -> AlertList | Error | None:
    """Every open alert for this customer, most urgent first.

     docs/87. What the bell in the dashboard header reads. ⚖️ Owner ask 2026-08-26: *"maybe have an
    alerts bit somewhere like the other hosting platfroms do that has like an ! when something is open
    and then a list of them, like in other enterprise apps type of thing."*

    Unions seven sources: the customer's live **notices** (maintenance, DNS drift, a lost delegation, a
    paused posting run, a stranded card, a new PHP build, a certificate lapsing), an **expired or
    expiring stored card**, a **past-due subscription**, **domains** expiring without auto-renew or
    already lapsed, **suspended / restricted / quarantined** sites and orgs, any **supplier** we depend
    on reporting degraded or out, **our own** published open incidents and announced windows, and sites
    with **malware** on them.

    ⛔ The last two are each deliberately distinct from the one before it. `incidents` is not `upstream`
    — that reports a *supplier* being unwell, this reports **Zinn®**, and a customer whose site is slow
    wants the second far more. `security` is not the suspended/restricted/quarantined family — those are
    *enforcement outcomes* and the site is already off, where an infected site inside its grace window
    is still serving and the customer can still act. A site that is both appears in both, and that is
    deliberate: the second alert is the reason for the first.

    ⛔ No permission key — being told your card has expired is not a privilege. Gating it would mean a
    member whose role lacks `org.read` silently never learns their sites are suspended.

    ⛔⛔ **This shipped in the same change that stopped platform notices bannering on every page.**
    Landing that alone would have made maintenance *unreachable* from `/sites` rather than merely
    quieter — a false all-clear with nothing red (§2.44). A banner policy without a bell is not a
    smaller feature, it is a worse one.

    ⛔ The header calls this on every page, so it is seven bounded queries against indexed columns and
    reaches no vendor (§2.16). Every count that could be per-site is a grouped aggregate returning ONE
    row, so an estate with 40,000 suspended or infected sites produces one alert saying so rather than
    40,000.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AlertList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
