from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_deployable_plans_response_200 import ListDeployablePlansResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/deployable-plans",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListDeployablePlansResponse200 | None:
    if response.status_code == 200:
        response_200 = ListDeployablePlansResponse200.from_dict(response.json())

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
) -> Response[Error | ListDeployablePlansResponse200]:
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
    locale: str | Unset = UNSET,
) -> Response[Error | ListDeployablePlansResponse200]:
    """The plans this organization can deploy a site into right now.

     Answers *"what plan do I already have to add sites to"* — one entry per plan the organization (or an
    ancestor, under hierarchical tenancy) already holds, with its free slots and the product lines it
    can actually take a site on.

    It exists because the create wizard opened on a flat list of every active product line with no
    indication which of them the customer owned or could use, so the common case — I have capacity, I
    want another site — was buried in a catalogue. Deploying into capacity you already own and buying
    more capacity are two different jobs, and this endpoint is the first of them.

    ⛔ Every entry resolves through the same function `POST /v1/sites` enforces, so a card reading "193
    free" and a create answering `SITE_QUOTA_EXCEEDED` cannot disagree. It is advisory in exactly the
    way `/v1/sites/capacity` is: no lock is taken, so a concurrent create may still win the last slot.

    ⛔ Lines that no purchasable plan grants a site slot on are **never** returned — a managed database
    has no document root and a Boards plan is not hosting, so offering either as somewhere to create a
    website is a dead end. The set is derived from the catalogue, so a line an operator seeds tomorrow
    is classified correctly without a deploy.

    An empty `data` means the organization can deploy nowhere and must buy capacity first. The figures
    are gated exactly as `/v1/sites/capacity` gates them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDeployablePlansResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | ListDeployablePlansResponse200 | None:
    """The plans this organization can deploy a site into right now.

     Answers *"what plan do I already have to add sites to"* — one entry per plan the organization (or an
    ancestor, under hierarchical tenancy) already holds, with its free slots and the product lines it
    can actually take a site on.

    It exists because the create wizard opened on a flat list of every active product line with no
    indication which of them the customer owned or could use, so the common case — I have capacity, I
    want another site — was buried in a catalogue. Deploying into capacity you already own and buying
    more capacity are two different jobs, and this endpoint is the first of them.

    ⛔ Every entry resolves through the same function `POST /v1/sites` enforces, so a card reading "193
    free" and a create answering `SITE_QUOTA_EXCEEDED` cannot disagree. It is advisory in exactly the
    way `/v1/sites/capacity` is: no lock is taken, so a concurrent create may still win the last slot.

    ⛔ Lines that no purchasable plan grants a site slot on are **never** returned — a managed database
    has no document root and a Boards plan is not hosting, so offering either as somewhere to create a
    website is a dead end. The set is derived from the catalogue, so a line an operator seeds tomorrow
    is classified correctly without a deploy.

    An empty `data` means the organization can deploy nowhere and must buy capacity first. The figures
    are gated exactly as `/v1/sites/capacity` gates them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDeployablePlansResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | ListDeployablePlansResponse200]:
    """The plans this organization can deploy a site into right now.

     Answers *"what plan do I already have to add sites to"* — one entry per plan the organization (or an
    ancestor, under hierarchical tenancy) already holds, with its free slots and the product lines it
    can actually take a site on.

    It exists because the create wizard opened on a flat list of every active product line with no
    indication which of them the customer owned or could use, so the common case — I have capacity, I
    want another site — was buried in a catalogue. Deploying into capacity you already own and buying
    more capacity are two different jobs, and this endpoint is the first of them.

    ⛔ Every entry resolves through the same function `POST /v1/sites` enforces, so a card reading "193
    free" and a create answering `SITE_QUOTA_EXCEEDED` cannot disagree. It is advisory in exactly the
    way `/v1/sites/capacity` is: no lock is taken, so a concurrent create may still win the last slot.

    ⛔ Lines that no purchasable plan grants a site slot on are **never** returned — a managed database
    has no document root and a Boards plan is not hosting, so offering either as somewhere to create a
    website is a dead end. The set is derived from the catalogue, so a line an operator seeds tomorrow
    is classified correctly without a deploy.

    An empty `data` means the organization can deploy nowhere and must buy capacity first. The figures
    are gated exactly as `/v1/sites/capacity` gates them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListDeployablePlansResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | ListDeployablePlansResponse200 | None:
    """The plans this organization can deploy a site into right now.

     Answers *"what plan do I already have to add sites to"* — one entry per plan the organization (or an
    ancestor, under hierarchical tenancy) already holds, with its free slots and the product lines it
    can actually take a site on.

    It exists because the create wizard opened on a flat list of every active product line with no
    indication which of them the customer owned or could use, so the common case — I have capacity, I
    want another site — was buried in a catalogue. Deploying into capacity you already own and buying
    more capacity are two different jobs, and this endpoint is the first of them.

    ⛔ Every entry resolves through the same function `POST /v1/sites` enforces, so a card reading "193
    free" and a create answering `SITE_QUOTA_EXCEEDED` cannot disagree. It is advisory in exactly the
    way `/v1/sites/capacity` is: no lock is taken, so a concurrent create may still win the last slot.

    ⛔ Lines that no purchasable plan grants a site slot on are **never** returned — a managed database
    has no document root and a Boards plan is not hosting, so offering either as somewhere to create a
    website is a dead end. The set is derived from the catalogue, so a line an operator seeds tomorrow
    is classified correctly without a deploy.

    An empty `data` means the organization can deploy nowhere and must buy capacity first. The figures
    are gated exactly as `/v1/sites/capacity` gates them.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListDeployablePlansResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            locale=locale,
        )
    ).parsed
