from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_app_limits import XeroAppLimits
from ...types import Response


def _get_kwargs(
    *,
    body: XeroAppLimits,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/accounting/xero/app-limits",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | XeroAppLimits | None:
    if response.status_code == 200:
        response_200 = XeroAppLimits.from_dict(response.json())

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
) -> Response[Error | XeroAppLimits]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroAppLimits,
) -> Response[Error | XeroAppLimits]:
    """Set the Xero connection cap and the alert threshold.

     The cap our Xero application is on, the number of used slots to be warned at, and whether to warn at
    all.

    ⛔ These are OUR settings, not Xero's. Editing them changes when the engine refuses a new connection
    and when the operator is alerted — it does not change anything at Xero. Raising the cap past what
    the real Xero plan allows means we stop refusing and the customer meets the limit on Xero's own
    consent page instead, which is why `notes` exists: so a number can be traced to a plan somebody
    actually bought.

    ⛔ `alertEnabled` is a real switch rather than a threshold set unreachably high — an alarm disabled
    by an impossible number still reads as armed, and nobody can then tell "switched off deliberately"
    from "misconfigured". `alertAt` above `connectionLimit` is refused for the same reason: it could
    never fire.

    ⭐ Switching the warning off does NOT silence the separate alert that fires when customers are
    actually being refused. Those are different questions and only the first is a preference. Staff
    only; requires `billing.invoice.manage`.

    Args:
        body (XeroAppLimits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroAppLimits]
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
    body: XeroAppLimits,
) -> Error | XeroAppLimits | None:
    """Set the Xero connection cap and the alert threshold.

     The cap our Xero application is on, the number of used slots to be warned at, and whether to warn at
    all.

    ⛔ These are OUR settings, not Xero's. Editing them changes when the engine refuses a new connection
    and when the operator is alerted — it does not change anything at Xero. Raising the cap past what
    the real Xero plan allows means we stop refusing and the customer meets the limit on Xero's own
    consent page instead, which is why `notes` exists: so a number can be traced to a plan somebody
    actually bought.

    ⛔ `alertEnabled` is a real switch rather than a threshold set unreachably high — an alarm disabled
    by an impossible number still reads as armed, and nobody can then tell "switched off deliberately"
    from "misconfigured". `alertAt` above `connectionLimit` is refused for the same reason: it could
    never fire.

    ⭐ Switching the warning off does NOT silence the separate alert that fires when customers are
    actually being refused. Those are different questions and only the first is a preference. Staff
    only; requires `billing.invoice.manage`.

    Args:
        body (XeroAppLimits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroAppLimits
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroAppLimits,
) -> Response[Error | XeroAppLimits]:
    """Set the Xero connection cap and the alert threshold.

     The cap our Xero application is on, the number of used slots to be warned at, and whether to warn at
    all.

    ⛔ These are OUR settings, not Xero's. Editing them changes when the engine refuses a new connection
    and when the operator is alerted — it does not change anything at Xero. Raising the cap past what
    the real Xero plan allows means we stop refusing and the customer meets the limit on Xero's own
    consent page instead, which is why `notes` exists: so a number can be traced to a plan somebody
    actually bought.

    ⛔ `alertEnabled` is a real switch rather than a threshold set unreachably high — an alarm disabled
    by an impossible number still reads as armed, and nobody can then tell "switched off deliberately"
    from "misconfigured". `alertAt` above `connectionLimit` is refused for the same reason: it could
    never fire.

    ⭐ Switching the warning off does NOT silence the separate alert that fires when customers are
    actually being refused. Those are different questions and only the first is a preference. Staff
    only; requires `billing.invoice.manage`.

    Args:
        body (XeroAppLimits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroAppLimits]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: XeroAppLimits,
) -> Error | XeroAppLimits | None:
    """Set the Xero connection cap and the alert threshold.

     The cap our Xero application is on, the number of used slots to be warned at, and whether to warn at
    all.

    ⛔ These are OUR settings, not Xero's. Editing them changes when the engine refuses a new connection
    and when the operator is alerted — it does not change anything at Xero. Raising the cap past what
    the real Xero plan allows means we stop refusing and the customer meets the limit on Xero's own
    consent page instead, which is why `notes` exists: so a number can be traced to a plan somebody
    actually bought.

    ⛔ `alertEnabled` is a real switch rather than a threshold set unreachably high — an alarm disabled
    by an impossible number still reads as armed, and nobody can then tell "switched off deliberately"
    from "misconfigured". `alertAt` above `connectionLimit` is refused for the same reason: it could
    never fire.

    ⭐ Switching the warning off does NOT silence the separate alert that fires when customers are
    actually being refused. Those are different questions and only the first is a preference. Staff
    only; requires `billing.invoice.manage`.

    Args:
        body (XeroAppLimits):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroAppLimits
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
