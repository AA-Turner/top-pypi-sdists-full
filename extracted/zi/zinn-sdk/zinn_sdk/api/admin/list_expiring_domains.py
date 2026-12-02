from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.expiring_domain_page import ExpiringDomainPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    window_days: int | Unset = 90,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["window_days"] = window_days

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/domains/expiring",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExpiringDomainPage | None:
    if response.status_code == 200:
        response_200 = ExpiringDomainPage.from_dict(response.json())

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
) -> Response[Error | ExpiringDomainPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 90,
    limit: int | Unset = 50,
) -> Response[Error | ExpiringDomainPage]:
    """Domains whose term is running out, with their authority metrics (staff).

     The review queue behind the owner's ask of 2026-08-22 — *"if someone wants to terminate one or
    doesn't renew, admin can look at it and its SEO metrics and if wanted can take them over"*. One row
    per domain inside the window, carrying everything the keep-or-drop decision needs: days to expiry,
    the renewal sell price, Trust Flow / Citation Flow / referring domains, and how old that reading is.
    Requires `platform.domains.view` through a staff org.

    **Every domain in the window is returned, including the ones that are fine.** A queue filtered to
    only the doomed ones is indistinguishable from a queue whose risk calculation broke — both render
    short. `at_risk` is a field on each row, and `at_risk_on_page` counts them, so "nothing is at risk"
    is a claim you can check rather than an absence you have to trust.

    **An unmeasured metric is `null`, never `0`.** A brand-new domain genuinely has Trust Flow 0 and so
    does one Majestic has never crawled; on a screen whose whole question is *"is this worth money"*,
    collapsing the two drops good domains. The reading is served from cache and never refreshed by
    rendering — Majestic bills per lookup — so `metrics_measured_at` travels with the number.

    Args:
        window_days (int | Unset):  Default: 90.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExpiringDomainPage]
    """

    kwargs = _get_kwargs(
        window_days=window_days,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 90,
    limit: int | Unset = 50,
) -> Error | ExpiringDomainPage | None:
    """Domains whose term is running out, with their authority metrics (staff).

     The review queue behind the owner's ask of 2026-08-22 — *"if someone wants to terminate one or
    doesn't renew, admin can look at it and its SEO metrics and if wanted can take them over"*. One row
    per domain inside the window, carrying everything the keep-or-drop decision needs: days to expiry,
    the renewal sell price, Trust Flow / Citation Flow / referring domains, and how old that reading is.
    Requires `platform.domains.view` through a staff org.

    **Every domain in the window is returned, including the ones that are fine.** A queue filtered to
    only the doomed ones is indistinguishable from a queue whose risk calculation broke — both render
    short. `at_risk` is a field on each row, and `at_risk_on_page` counts them, so "nothing is at risk"
    is a claim you can check rather than an absence you have to trust.

    **An unmeasured metric is `null`, never `0`.** A brand-new domain genuinely has Trust Flow 0 and so
    does one Majestic has never crawled; on a screen whose whole question is *"is this worth money"*,
    collapsing the two drops good domains. The reading is served from cache and never refreshed by
    rendering — Majestic bills per lookup — so `metrics_measured_at` travels with the number.

    Args:
        window_days (int | Unset):  Default: 90.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExpiringDomainPage
    """

    return sync_detailed(
        client=client,
        window_days=window_days,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 90,
    limit: int | Unset = 50,
) -> Response[Error | ExpiringDomainPage]:
    """Domains whose term is running out, with their authority metrics (staff).

     The review queue behind the owner's ask of 2026-08-22 — *"if someone wants to terminate one or
    doesn't renew, admin can look at it and its SEO metrics and if wanted can take them over"*. One row
    per domain inside the window, carrying everything the keep-or-drop decision needs: days to expiry,
    the renewal sell price, Trust Flow / Citation Flow / referring domains, and how old that reading is.
    Requires `platform.domains.view` through a staff org.

    **Every domain in the window is returned, including the ones that are fine.** A queue filtered to
    only the doomed ones is indistinguishable from a queue whose risk calculation broke — both render
    short. `at_risk` is a field on each row, and `at_risk_on_page` counts them, so "nothing is at risk"
    is a claim you can check rather than an absence you have to trust.

    **An unmeasured metric is `null`, never `0`.** A brand-new domain genuinely has Trust Flow 0 and so
    does one Majestic has never crawled; on a screen whose whole question is *"is this worth money"*,
    collapsing the two drops good domains. The reading is served from cache and never refreshed by
    rendering — Majestic bills per lookup — so `metrics_measured_at` travels with the number.

    Args:
        window_days (int | Unset):  Default: 90.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExpiringDomainPage]
    """

    kwargs = _get_kwargs(
        window_days=window_days,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    window_days: int | Unset = 90,
    limit: int | Unset = 50,
) -> Error | ExpiringDomainPage | None:
    """Domains whose term is running out, with their authority metrics (staff).

     The review queue behind the owner's ask of 2026-08-22 — *"if someone wants to terminate one or
    doesn't renew, admin can look at it and its SEO metrics and if wanted can take them over"*. One row
    per domain inside the window, carrying everything the keep-or-drop decision needs: days to expiry,
    the renewal sell price, Trust Flow / Citation Flow / referring domains, and how old that reading is.
    Requires `platform.domains.view` through a staff org.

    **Every domain in the window is returned, including the ones that are fine.** A queue filtered to
    only the doomed ones is indistinguishable from a queue whose risk calculation broke — both render
    short. `at_risk` is a field on each row, and `at_risk_on_page` counts them, so "nothing is at risk"
    is a claim you can check rather than an absence you have to trust.

    **An unmeasured metric is `null`, never `0`.** A brand-new domain genuinely has Trust Flow 0 and so
    does one Majestic has never crawled; on a screen whose whole question is *"is this worth money"*,
    collapsing the two drops good domains. The reading is served from cache and never refreshed by
    rendering — Majestic bills per lookup — so `metrics_measured_at` travels with the number.

    Args:
        window_days (int | Unset):  Default: 90.
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExpiringDomainPage
    """

    return (
        await asyncio_detailed(
            client=client,
            window_days=window_days,
            limit=limit,
        )
    ).parsed
