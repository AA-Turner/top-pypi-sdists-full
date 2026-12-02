from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_cross_sell_rule_list import AdminCrossSellRuleList
from ...models.admin_cross_sell_rule_patch import AdminCrossSellRulePatch
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    key: str,
    *,
    body: AdminCrossSellRulePatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/lifecycle/cross-sell-rules/{key}".format(
            key=quote(str(key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCrossSellRulePatch,
) -> Response[AdminCrossSellRuleList | Error]:
    """Switch a cross-sell rule on or off, re-order it, or change what it offers to whom.

     Validated before anything is written. A change applies to accounts entering from now on; a send
    already made keeps the link it was sent with. Audit-logged (`lifecycle.cross_sell_rule.update`).
    Requires staff + `campaigns.manage`.

    Args:
        key (str):
        body (AdminCrossSellRulePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCrossSellRuleList | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCrossSellRulePatch,
) -> AdminCrossSellRuleList | Error | None:
    """Switch a cross-sell rule on or off, re-order it, or change what it offers to whom.

     Validated before anything is written. A change applies to accounts entering from now on; a send
    already made keeps the link it was sent with. Audit-logged (`lifecycle.cross_sell_rule.update`).
    Requires staff + `campaigns.manage`.

    Args:
        key (str):
        body (AdminCrossSellRulePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCrossSellRuleList | Error
    """

    return sync_detailed(
        key=key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCrossSellRulePatch,
) -> Response[AdminCrossSellRuleList | Error]:
    """Switch a cross-sell rule on or off, re-order it, or change what it offers to whom.

     Validated before anything is written. A change applies to accounts entering from now on; a send
    already made keeps the link it was sent with. Audit-logged (`lifecycle.cross_sell_rule.update`).
    Requires staff + `campaigns.manage`.

    Args:
        key (str):
        body (AdminCrossSellRulePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCrossSellRuleList | Error]
    """

    kwargs = _get_kwargs(
        key=key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminCrossSellRulePatch,
) -> AdminCrossSellRuleList | Error | None:
    """Switch a cross-sell rule on or off, re-order it, or change what it offers to whom.

     Validated before anything is written. A change applies to accounts entering from now on; a send
    already made keeps the link it was sent with. Audit-logged (`lifecycle.cross_sell_rule.update`).
    Requires staff + `campaigns.manage`.

    Args:
        key (str):
        body (AdminCrossSellRulePatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCrossSellRuleList | Error
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            body=body,
        )
    ).parsed
