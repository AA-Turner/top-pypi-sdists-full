from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cross_sell_rule_list import AdminCrossSellRuleList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/lifecycle/cross-sell-rules",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCrossSellRuleList | Error | None:
    if response.status_code == 200:
        response_200 = AdminCrossSellRuleList.from_dict(response.json())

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
) -> Response[AdminCrossSellRuleList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCrossSellRuleList | Error]:
    """The cross-sell map — which customers ("has X") are offered which add-on ("lacks Y").

     Every rule in priority order (lower first; an account is in at most one cross-sell at a time).
    `holder_lines` are product-line codes whose live subscription qualifies (empty = any live hosting
    subscription); the add-on is never offered to an account that already has one of its category. Each
    rule carries how many accounts entered it, are still receiving it and adopted the add-on. The
    platform's default rules are created the first time this is read and are the admin's from then on.
    Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCrossSellRuleList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCrossSellRuleList | Error | None:
    """The cross-sell map — which customers ("has X") are offered which add-on ("lacks Y").

     Every rule in priority order (lower first; an account is in at most one cross-sell at a time).
    `holder_lines` are product-line codes whose live subscription qualifies (empty = any live hosting
    subscription); the add-on is never offered to an account that already has one of its category. Each
    rule carries how many accounts entered it, are still receiving it and adopted the add-on. The
    platform's default rules are created the first time this is read and are the admin's from then on.
    Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCrossSellRuleList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCrossSellRuleList | Error]:
    """The cross-sell map — which customers ("has X") are offered which add-on ("lacks Y").

     Every rule in priority order (lower first; an account is in at most one cross-sell at a time).
    `holder_lines` are product-line codes whose live subscription qualifies (empty = any live hosting
    subscription); the add-on is never offered to an account that already has one of its category. Each
    rule carries how many accounts entered it, are still receiving it and adopted the add-on. The
    platform's default rules are created the first time this is read and are the admin's from then on.
    Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCrossSellRuleList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCrossSellRuleList | Error | None:
    """The cross-sell map — which customers ("has X") are offered which add-on ("lacks Y").

     Every rule in priority order (lower first; an account is in at most one cross-sell at a time).
    `holder_lines` are product-line codes whose live subscription qualifies (empty = any live hosting
    subscription); the add-on is never offered to an account that already has one of its category. Each
    rule carries how many accounts entered it, are still receiving it and adopted the add-on. The
    platform's default rules are created the first time this is read and are the admin's from then on.
    Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCrossSellRuleList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
