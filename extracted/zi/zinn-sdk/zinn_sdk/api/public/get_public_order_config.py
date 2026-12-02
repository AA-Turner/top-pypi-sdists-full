from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_config import OrderConfig
from ...types import UNSET, Response, Unset


def _get_kwargs(
    plan_code: str,
    *,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/order/config/{plan_code}".format(
            plan_code=quote(str(plan_code), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrderConfig | None:
    if response.status_code == 200:
        response_200 = OrderConfig.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | OrderConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | OrderConfig]:
    """Everything a buyer configures for one plan, in one call.

     Owner ruling 2026-09-09, on a competitor's order flow: *"when you buy something it has a clear
    config page for that hosting where all the options reside nice and neatly including the domain and
    things … we should have these config pages in full too inside our app, so you select the hosting
    type then they config for it both public and in the app"*.

    **One call by design, not as an optimisation.** A configuration page assembled from five endpoints
    renders in five stages, and the two that matter most — the free-domain allowance and the eligible
    addons — would arrive last, after the visitor has already decided.

    Everything here is derived from live rows: the terms and their saving are the plan's own two prices
    subtracted, `default_interval` is the cheapest per month rather than a literal, the free-domain
    allowance and its TLDs are the `included_domains` entitlement, the regions come from the activated
    data centres for this product line (empty on Footprint-Free by owner ruling), and the addons are the
    extras `Extra.is_eligible_for` admits on this line.

    A choice the platform cannot **apply** is deliberately absent. There is no PHP-version option:
    measured on the live catalogue, no plan carries a PHP entitlement — PHP is chosen per site after
    provisioning — so a picker here would be a control that changes nothing.

    Lines the owner ruled sellable only inside the app are **not** served here; the signed-in console
    reads the same shape from `getOrderConfig`.

    Args:
        plan_code (str):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderConfig]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        currency=currency,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | OrderConfig | None:
    """Everything a buyer configures for one plan, in one call.

     Owner ruling 2026-09-09, on a competitor's order flow: *"when you buy something it has a clear
    config page for that hosting where all the options reside nice and neatly including the domain and
    things … we should have these config pages in full too inside our app, so you select the hosting
    type then they config for it both public and in the app"*.

    **One call by design, not as an optimisation.** A configuration page assembled from five endpoints
    renders in five stages, and the two that matter most — the free-domain allowance and the eligible
    addons — would arrive last, after the visitor has already decided.

    Everything here is derived from live rows: the terms and their saving are the plan's own two prices
    subtracted, `default_interval` is the cheapest per month rather than a literal, the free-domain
    allowance and its TLDs are the `included_domains` entitlement, the regions come from the activated
    data centres for this product line (empty on Footprint-Free by owner ruling), and the addons are the
    extras `Extra.is_eligible_for` admits on this line.

    A choice the platform cannot **apply** is deliberately absent. There is no PHP-version option:
    measured on the live catalogue, no plan carries a PHP entitlement — PHP is chosen per site after
    provisioning — so a picker here would be a control that changes nothing.

    Lines the owner ruled sellable only inside the app are **not** served here; the signed-in console
    reads the same shape from `getOrderConfig`.

    Args:
        plan_code (str):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderConfig
    """

    return sync_detailed(
        plan_code=plan_code,
        client=client,
        currency=currency,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[Error | OrderConfig]:
    """Everything a buyer configures for one plan, in one call.

     Owner ruling 2026-09-09, on a competitor's order flow: *"when you buy something it has a clear
    config page for that hosting where all the options reside nice and neatly including the domain and
    things … we should have these config pages in full too inside our app, so you select the hosting
    type then they config for it both public and in the app"*.

    **One call by design, not as an optimisation.** A configuration page assembled from five endpoints
    renders in five stages, and the two that matter most — the free-domain allowance and the eligible
    addons — would arrive last, after the visitor has already decided.

    Everything here is derived from live rows: the terms and their saving are the plan's own two prices
    subtracted, `default_interval` is the cheapest per month rather than a literal, the free-domain
    allowance and its TLDs are the `included_domains` entitlement, the regions come from the activated
    data centres for this product line (empty on Footprint-Free by owner ruling), and the addons are the
    extras `Extra.is_eligible_for` admits on this line.

    A choice the platform cannot **apply** is deliberately absent. There is no PHP-version option:
    measured on the live catalogue, no plan carries a PHP entitlement — PHP is chosen per site after
    provisioning — so a picker here would be a control that changes nothing.

    Lines the owner ruled sellable only inside the app are **not** served here; the signed-in console
    reads the same shape from `getOrderConfig`.

    Args:
        plan_code (str):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderConfig]
    """

    kwargs = _get_kwargs(
        plan_code=plan_code,
        currency=currency,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    plan_code: str,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Error | OrderConfig | None:
    """Everything a buyer configures for one plan, in one call.

     Owner ruling 2026-09-09, on a competitor's order flow: *"when you buy something it has a clear
    config page for that hosting where all the options reside nice and neatly including the domain and
    things … we should have these config pages in full too inside our app, so you select the hosting
    type then they config for it both public and in the app"*.

    **One call by design, not as an optimisation.** A configuration page assembled from five endpoints
    renders in five stages, and the two that matter most — the free-domain allowance and the eligible
    addons — would arrive last, after the visitor has already decided.

    Everything here is derived from live rows: the terms and their saving are the plan's own two prices
    subtracted, `default_interval` is the cheapest per month rather than a literal, the free-domain
    allowance and its TLDs are the `included_domains` entitlement, the regions come from the activated
    data centres for this product line (empty on Footprint-Free by owner ruling), and the addons are the
    extras `Extra.is_eligible_for` admits on this line.

    A choice the platform cannot **apply** is deliberately absent. There is no PHP-version option:
    measured on the live catalogue, no plan carries a PHP entitlement — PHP is chosen per site after
    provisioning — so a picker here would be a control that changes nothing.

    Lines the owner ruled sellable only inside the app are **not** served here; the signed-in console
    reads the same shape from `getOrderConfig`.

    Args:
        plan_code (str):
        currency (str | Unset):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderConfig
    """

    return (
        await asyncio_detailed(
            plan_code=plan_code,
            client=client,
            currency=currency,
            locale=locale,
        )
    ).parsed
