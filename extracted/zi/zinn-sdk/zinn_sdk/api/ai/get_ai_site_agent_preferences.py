from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_site_agent_preferences import AiSiteAgentPreferences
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
        "url": "/v1/ai/site-agent/preferences",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiSiteAgentPreferences | Error | None:
    if response.status_code == 200:
        response_200 = AiSiteAgentPreferences.from_dict(response.json())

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
) -> Response[AiSiteAgentPreferences | Error]:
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
) -> Response[AiSiteAgentPreferences | Error]:
    """What this customer lets the AI do to their sites without asking.

     One row per fix the AI knows how to apply, carrying **three** values and not one: what the customer
    asked for (`requested`), what will actually happen (`effective`), and the highest mode the platform
    currently permits (`ceiling`).

    They differ when a customer has chosen more autonomy than a fix has earned. A response carrying only
    `effective` would misreport the customer's own setting back to them — they chose "just fix it", the
    page shows "ask me first", and it looks as though their click did not register. `clamped` is true in
    exactly that case and `reason` says why in words a customer can read.

    The ceiling is the platform's, not the customer's: a brand-new fix nobody has watched work cannot be
    set to unattended by anybody. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentPreferences | Error]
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
) -> AiSiteAgentPreferences | Error | None:
    """What this customer lets the AI do to their sites without asking.

     One row per fix the AI knows how to apply, carrying **three** values and not one: what the customer
    asked for (`requested`), what will actually happen (`effective`), and the highest mode the platform
    currently permits (`ceiling`).

    They differ when a customer has chosen more autonomy than a fix has earned. A response carrying only
    `effective` would misreport the customer's own setting back to them — they chose "just fix it", the
    page shows "ask me first", and it looks as though their click did not register. `clamped` is true in
    exactly that case and `reason` says why in words a customer can read.

    The ceiling is the platform's, not the customer's: a brand-new fix nobody has watched work cannot be
    set to unattended by anybody. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentPreferences | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AiSiteAgentPreferences | Error]:
    """What this customer lets the AI do to their sites without asking.

     One row per fix the AI knows how to apply, carrying **three** values and not one: what the customer
    asked for (`requested`), what will actually happen (`effective`), and the highest mode the platform
    currently permits (`ceiling`).

    They differ when a customer has chosen more autonomy than a fix has earned. A response carrying only
    `effective` would misreport the customer's own setting back to them — they chose "just fix it", the
    page shows "ask me first", and it looks as though their click did not register. `clamped` is true in
    exactly that case and `reason` says why in words a customer can read.

    The ceiling is the platform's, not the customer's: a brand-new fix nobody has watched work cannot be
    set to unattended by anybody. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiSiteAgentPreferences | Error]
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
) -> AiSiteAgentPreferences | Error | None:
    """What this customer lets the AI do to their sites without asking.

     One row per fix the AI knows how to apply, carrying **three** values and not one: what the customer
    asked for (`requested`), what will actually happen (`effective`), and the highest mode the platform
    currently permits (`ceiling`).

    They differ when a customer has chosen more autonomy than a fix has earned. A response carrying only
    `effective` would misreport the customer's own setting back to them — they chose "just fix it", the
    page shows "ask me first", and it looks as though their click did not register. `clamped` is true in
    exactly that case and `reason` says why in words a customer can read.

    The ceiling is the platform's, not the customer's: a brand-new fix nobody has watched work cannot be
    set to unattended by anybody. Requires `sites.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiSiteAgentPreferences | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
