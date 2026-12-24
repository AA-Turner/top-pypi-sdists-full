from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sla_period_list import SlaPeriodList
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
        "url": "/v1/sla/periods",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SlaPeriodList | None:
    if response.status_code == 200:
        response_200 = SlaPeriodList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SlaPeriodList]:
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
) -> Response[Error | SlaPeriodList]:
    """Recent months for every monitored site, and what may be claimed.

     One row per monitored site per calendar month, over the last six months. Only monitors attached to a
    site we **host** appear: we do not promise uptime for a URL we do not serve, and watching URLs we do
    not serve is the uptime product's whole purpose. A hosted site with no subscription is left out too:
    there is no fee to credit against, so a claim could only ever be refused. A claim must be made
    within `claim_deadline` (30 days after the month ends); a lapsed month stays listed with `claimable`
    false. ⛔⛔ `verdict` has **three** values and they must not be folded into a boolean — `met`,
    `missed`, and `unadjudicable` when our own coverage was too thin to decide. Reading `unadjudicable`
    as `met` is the convenient fold and it is the one that saves us money, so it is refused here.
    `uptime_percent` is **null** when no check was made: zero checks is not zero uptime. Gated on
    `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaPeriodList]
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
) -> Error | SlaPeriodList | None:
    """Recent months for every monitored site, and what may be claimed.

     One row per monitored site per calendar month, over the last six months. Only monitors attached to a
    site we **host** appear: we do not promise uptime for a URL we do not serve, and watching URLs we do
    not serve is the uptime product's whole purpose. A hosted site with no subscription is left out too:
    there is no fee to credit against, so a claim could only ever be refused. A claim must be made
    within `claim_deadline` (30 days after the month ends); a lapsed month stays listed with `claimable`
    false. ⛔⛔ `verdict` has **three** values and they must not be folded into a boolean — `met`,
    `missed`, and `unadjudicable` when our own coverage was too thin to decide. Reading `unadjudicable`
    as `met` is the convenient fold and it is the one that saves us money, so it is refused here.
    `uptime_percent` is **null** when no check was made: zero checks is not zero uptime. Gated on
    `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaPeriodList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SlaPeriodList]:
    """Recent months for every monitored site, and what may be claimed.

     One row per monitored site per calendar month, over the last six months. Only monitors attached to a
    site we **host** appear: we do not promise uptime for a URL we do not serve, and watching URLs we do
    not serve is the uptime product's whole purpose. A hosted site with no subscription is left out too:
    there is no fee to credit against, so a claim could only ever be refused. A claim must be made
    within `claim_deadline` (30 days after the month ends); a lapsed month stays listed with `claimable`
    false. ⛔⛔ `verdict` has **three** values and they must not be folded into a boolean — `met`,
    `missed`, and `unadjudicable` when our own coverage was too thin to decide. Reading `unadjudicable`
    as `met` is the convenient fold and it is the one that saves us money, so it is refused here.
    `uptime_percent` is **null** when no check was made: zero checks is not zero uptime. Gated on
    `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SlaPeriodList]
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
) -> Error | SlaPeriodList | None:
    """Recent months for every monitored site, and what may be claimed.

     One row per monitored site per calendar month, over the last six months. Only monitors attached to a
    site we **host** appear: we do not promise uptime for a URL we do not serve, and watching URLs we do
    not serve is the uptime product's whole purpose. A hosted site with no subscription is left out too:
    there is no fee to credit against, so a claim could only ever be refused. A claim must be made
    within `claim_deadline` (30 days after the month ends); a lapsed month stays listed with `claimable`
    false. ⛔⛔ `verdict` has **three** values and they must not be folded into a boolean — `met`,
    `missed`, and `unadjudicable` when our own coverage was too thin to decide. Reading `unadjudicable`
    as `met` is the convenient fold and it is the one that saves us money, so it is refused here.
    `uptime_percent` is **null** when no check was made: zero checks is not zero uptime. Gated on
    `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SlaPeriodList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
