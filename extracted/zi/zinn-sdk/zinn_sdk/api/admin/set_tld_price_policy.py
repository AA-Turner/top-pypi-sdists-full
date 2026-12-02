from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_tld_price_operation import AdminTldPriceOperation
from ...models.error import Error
from ...models.set_tld_price_policy_operation import SetTldPricePolicyOperation
from ...models.tld_price_policy import TldPricePolicy
from ...types import Response


def _get_kwargs(
    tld: str,
    operation: SetTldPricePolicyOperation,
    *,
    body: TldPricePolicy,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/domains/tld-pricing/{tld}/{operation}".format(
            tld=quote(str(tld), safe=""),
            operation=quote(str(operation), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTldPriceOperation | Error | None:
    if response.status_code == 200:
        response_200 = AdminTldPriceOperation.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminTldPriceOperation | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    tld: str,
    operation: SetTldPricePolicyOperation,
    *,
    client: AuthenticatedClient | Client,
    body: TldPricePolicy,
) -> Response[AdminTldPriceOperation | Error]:
    """Set the markup (or a fixed price) for one TLD operation (staff).

     The write half of the margin screen. Requires `plans.edit` through a staff org, and is audit-logged
    in the same transaction as the change (§2.4).

    **Two knobs, because one is not enough.** `margin_bps_override` sets the markup on the registrar's
    wholesale and is sticky across the refresh cron — without that, every edit would live until the next
    scheduled run and then silently revert. `sell_override_minor` sets an absolute price, which is the
    only way to price anything bought at zero cost: WHOIS privacy is free from every registrar we use,
    and no percentage of zero is anything but zero.

    Both fields are **required and nullable**. `null` means "back to the platform default" — making them
    optional would leave "absent" and "null" meaning different things on a form where the user cleared a
    box, which is how a reset button comes to silently do nothing.

    The stored sell price is re-derived immediately, so the number returned here is the number the next
    customer is quoted rather than one waiting on the cron.

    Args:
        tld (str):
        operation (SetTldPricePolicyOperation):
        body (TldPricePolicy): An **absolute** statement of pricing policy, not a patch. Both
            fields are required and nullable; `null` clears that override and returns the row to the
            platform default.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTldPriceOperation | Error]
    """

    kwargs = _get_kwargs(
        tld=tld,
        operation=operation,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    tld: str,
    operation: SetTldPricePolicyOperation,
    *,
    client: AuthenticatedClient | Client,
    body: TldPricePolicy,
) -> AdminTldPriceOperation | Error | None:
    """Set the markup (or a fixed price) for one TLD operation (staff).

     The write half of the margin screen. Requires `plans.edit` through a staff org, and is audit-logged
    in the same transaction as the change (§2.4).

    **Two knobs, because one is not enough.** `margin_bps_override` sets the markup on the registrar's
    wholesale and is sticky across the refresh cron — without that, every edit would live until the next
    scheduled run and then silently revert. `sell_override_minor` sets an absolute price, which is the
    only way to price anything bought at zero cost: WHOIS privacy is free from every registrar we use,
    and no percentage of zero is anything but zero.

    Both fields are **required and nullable**. `null` means "back to the platform default" — making them
    optional would leave "absent" and "null" meaning different things on a form where the user cleared a
    box, which is how a reset button comes to silently do nothing.

    The stored sell price is re-derived immediately, so the number returned here is the number the next
    customer is quoted rather than one waiting on the cron.

    Args:
        tld (str):
        operation (SetTldPricePolicyOperation):
        body (TldPricePolicy): An **absolute** statement of pricing policy, not a patch. Both
            fields are required and nullable; `null` clears that override and returns the row to the
            platform default.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTldPriceOperation | Error
    """

    return sync_detailed(
        tld=tld,
        operation=operation,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    tld: str,
    operation: SetTldPricePolicyOperation,
    *,
    client: AuthenticatedClient | Client,
    body: TldPricePolicy,
) -> Response[AdminTldPriceOperation | Error]:
    """Set the markup (or a fixed price) for one TLD operation (staff).

     The write half of the margin screen. Requires `plans.edit` through a staff org, and is audit-logged
    in the same transaction as the change (§2.4).

    **Two knobs, because one is not enough.** `margin_bps_override` sets the markup on the registrar's
    wholesale and is sticky across the refresh cron — without that, every edit would live until the next
    scheduled run and then silently revert. `sell_override_minor` sets an absolute price, which is the
    only way to price anything bought at zero cost: WHOIS privacy is free from every registrar we use,
    and no percentage of zero is anything but zero.

    Both fields are **required and nullable**. `null` means "back to the platform default" — making them
    optional would leave "absent" and "null" meaning different things on a form where the user cleared a
    box, which is how a reset button comes to silently do nothing.

    The stored sell price is re-derived immediately, so the number returned here is the number the next
    customer is quoted rather than one waiting on the cron.

    Args:
        tld (str):
        operation (SetTldPricePolicyOperation):
        body (TldPricePolicy): An **absolute** statement of pricing policy, not a patch. Both
            fields are required and nullable; `null` clears that override and returns the row to the
            platform default.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTldPriceOperation | Error]
    """

    kwargs = _get_kwargs(
        tld=tld,
        operation=operation,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    tld: str,
    operation: SetTldPricePolicyOperation,
    *,
    client: AuthenticatedClient | Client,
    body: TldPricePolicy,
) -> AdminTldPriceOperation | Error | None:
    """Set the markup (or a fixed price) for one TLD operation (staff).

     The write half of the margin screen. Requires `plans.edit` through a staff org, and is audit-logged
    in the same transaction as the change (§2.4).

    **Two knobs, because one is not enough.** `margin_bps_override` sets the markup on the registrar's
    wholesale and is sticky across the refresh cron — without that, every edit would live until the next
    scheduled run and then silently revert. `sell_override_minor` sets an absolute price, which is the
    only way to price anything bought at zero cost: WHOIS privacy is free from every registrar we use,
    and no percentage of zero is anything but zero.

    Both fields are **required and nullable**. `null` means "back to the platform default" — making them
    optional would leave "absent" and "null" meaning different things on a form where the user cleared a
    box, which is how a reset button comes to silently do nothing.

    The stored sell price is re-derived immediately, so the number returned here is the number the next
    customer is quoted rather than one waiting on the cron.

    Args:
        tld (str):
        operation (SetTldPricePolicyOperation):
        body (TldPricePolicy): An **absolute** statement of pricing policy, not a patch. Both
            fields are required and nullable; `null` clears that override and returns the row to the
            platform default.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTldPriceOperation | Error
    """

    return (
        await asyncio_detailed(
            tld=tld,
            operation=operation,
            client=client,
            body=body,
        )
    ).parsed
