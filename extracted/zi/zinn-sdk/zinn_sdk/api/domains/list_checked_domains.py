from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.checked_domain_page import CheckedDomainPage
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/checked",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CheckedDomainPage | Error | None:
    if response.status_code == 200:
        response_200 = CheckedDomainPage.from_dict(response.json())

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
) -> Response[CheckedDomainPage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CheckedDomainPage | Error]:
    """The domains this organisation has checked.

     Newest first, one row per domain, with the figures and the date attached. ⭐ This is V1's
    `DomainList` without a list model: every check stores a snapshot, so the domains you have looked at
    already are the collection. A second table would be a second place a domain can be remembered,
    drifting from the first the moment anyone adds a field.

    ⛔ Gated on the same two entitlements as the check itself (`domain_checker` + `majestic_metrics`).
    The stored list is still the paid product, and gating only the path that spends money would leave a
    downgraded organisation browsing its candidate list indefinitely.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckedDomainPage | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> CheckedDomainPage | Error | None:
    """The domains this organisation has checked.

     Newest first, one row per domain, with the figures and the date attached. ⭐ This is V1's
    `DomainList` without a list model: every check stores a snapshot, so the domains you have looked at
    already are the collection. A second table would be a second place a domain can be remembered,
    drifting from the first the moment anyone adds a field.

    ⛔ Gated on the same two entitlements as the check itself (`domain_checker` + `majestic_metrics`).
    The stored list is still the paid product, and gating only the path that spends money would leave a
    downgraded organisation browsing its candidate list indefinitely.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckedDomainPage | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CheckedDomainPage | Error]:
    """The domains this organisation has checked.

     Newest first, one row per domain, with the figures and the date attached. ⭐ This is V1's
    `DomainList` without a list model: every check stores a snapshot, so the domains you have looked at
    already are the collection. A second table would be a second place a domain can be remembered,
    drifting from the first the moment anyone adds a field.

    ⛔ Gated on the same two entitlements as the check itself (`domain_checker` + `majestic_metrics`).
    The stored list is still the paid product, and gating only the path that spends money would leave a
    downgraded organisation browsing its candidate list indefinitely.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckedDomainPage | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> CheckedDomainPage | Error | None:
    """The domains this organisation has checked.

     Newest first, one row per domain, with the figures and the date attached. ⭐ This is V1's
    `DomainList` without a list model: every check stores a snapshot, so the domains you have looked at
    already are the collection. A second table would be a second place a domain can be remembered,
    drifting from the first the moment anyone adds a field.

    ⛔ Gated on the same two entitlements as the check itself (`domain_checker` + `majestic_metrics`).
    The stored list is still the paid product, and gating only the path that spends money would leave a
    downgraded organisation browsing its candidate list indefinitely.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckedDomainPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
