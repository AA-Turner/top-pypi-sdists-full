from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_list import AgentList
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = "USD",
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agents",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentList | Error | None:
    if response.status_code == 200:
        response_200 = AgentList.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AgentList | Error]:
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
    currency: str | Unset = "USD",
) -> Response[AgentList | Error]:
    """The organisation's agents, free plan slots, apps and plans.

     Gated on `agents.view`. `free_slots` are paid Zinn® Agents plans (or an active trial) with no agent
    deployed on them yet; `plans` carry the monthly price and, where the organisation has never held a
    Zinn® Agents plan, the first-month intro price, in the requested currency. `open` is false while the
    product is switched off for this account. Everything answers for ONE organisation: `org_id` (the
    dashboard sends its selected org as `X-Zinn-Org`, which stands in for it), or the caller's only
    organisation. A caller in several organisations that names none, or names one outside its scope,
    gets an empty answer rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = "USD",
) -> AgentList | Error | None:
    """The organisation's agents, free plan slots, apps and plans.

     Gated on `agents.view`. `free_slots` are paid Zinn® Agents plans (or an active trial) with no agent
    deployed on them yet; `plans` carry the monthly price and, where the organisation has never held a
    Zinn® Agents plan, the first-month intro price, in the requested currency. `open` is false while the
    product is switched off for this account. Everything answers for ONE organisation: `org_id` (the
    dashboard sends its selected org as `X-Zinn-Org`, which stands in for it), or the caller's only
    organisation. A caller in several organisations that names none, or names one outside its scope,
    gets an empty answer rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = "USD",
) -> Response[AgentList | Error]:
    """The organisation's agents, free plan slots, apps and plans.

     Gated on `agents.view`. `free_slots` are paid Zinn® Agents plans (or an active trial) with no agent
    deployed on them yet; `plans` carry the monthly price and, where the organisation has never held a
    Zinn® Agents plan, the first-month intro price, in the requested currency. `open` is false while the
    product is switched off for this account. Everything answers for ONE organisation: `org_id` (the
    dashboard sends its selected org as `X-Zinn-Org`, which stands in for it), or the caller's only
    organisation. A caller in several organisations that names none, or names one outside its scope,
    gets an empty answer rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    currency: str | Unset = "USD",
) -> AgentList | Error | None:
    """The organisation's agents, free plan slots, apps and plans.

     Gated on `agents.view`. `free_slots` are paid Zinn® Agents plans (or an active trial) with no agent
    deployed on them yet; `plans` carry the monthly price and, where the organisation has never held a
    Zinn® Agents plan, the first-month intro price, in the requested currency. `open` is false while the
    product is switched off for this account. Everything answers for ONE organisation: `org_id` (the
    dashboard sends its selected org as `X-Zinn-Org`, which stands in for it), or the caller's only
    organisation. A caller in several organisations that names none, or names one outside its scope,
    gets an empty answer rather than a guess.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        currency (str | Unset):  Default: 'USD'.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            currency=currency,
        )
    ).parsed
