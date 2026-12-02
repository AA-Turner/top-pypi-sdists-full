from http import HTTPStatus
from typing import Any, cast
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_credit import CdnCredit
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/cdn/credit",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | CdnCredit | Error | None:
    if response.status_code == 200:
        response_200 = CdnCredit.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | CdnCredit | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Any | CdnCredit | Error]:
    """The account's prepaid metered-CDN balance, spend cap and top-up settings.

     The metered Enterprise-edge tier is prepaid. This is the balance, the customer's own spend ceiling,
    what has been spent this period, and whether auto-top-up is on.

    `worst_case_overshoot_minor` is reported to the customer rather than hidden, and it is the honest
    part of this endpoint. A spend cap cannot be exact: between one usage sample and the cut-off,
    traffic keeps flowing, so the cap is overshot by `peak_bandwidth x poll_interval x rate`. That is
    bounded by a hard egress rate limit at the vendor, not by how often we poll — but it is not zero,
    and a product that promises an exact ceiling it cannot hold is worse than one that states the
    tolerance. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CdnCredit | Error]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Any | CdnCredit | Error | None:
    """The account's prepaid metered-CDN balance, spend cap and top-up settings.

     The metered Enterprise-edge tier is prepaid. This is the balance, the customer's own spend ceiling,
    what has been spent this period, and whether auto-top-up is on.

    `worst_case_overshoot_minor` is reported to the customer rather than hidden, and it is the honest
    part of this endpoint. A spend cap cannot be exact: between one usage sample and the cut-off,
    traffic keeps flowing, so the cap is overshot by `peak_bandwidth x poll_interval x rate`. That is
    bounded by a hard egress rate limit at the vendor, not by how often we poll — but it is not zero,
    and a product that promises an exact ceiling it cannot hold is worse than one that states the
    tolerance. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CdnCredit | Error
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Any | CdnCredit | Error]:
    """The account's prepaid metered-CDN balance, spend cap and top-up settings.

     The metered Enterprise-edge tier is prepaid. This is the balance, the customer's own spend ceiling,
    what has been spent this period, and whether auto-top-up is on.

    `worst_case_overshoot_minor` is reported to the customer rather than hidden, and it is the honest
    part of this endpoint. A spend cap cannot be exact: between one usage sample and the cut-off,
    traffic keeps flowing, so the cap is overshot by `peak_bandwidth x poll_interval x rate`. That is
    bounded by a hard egress rate limit at the vendor, not by how often we poll — but it is not zero,
    and a product that promises an exact ceiling it cannot hold is worse than one that states the
    tolerance. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CdnCredit | Error]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Any | CdnCredit | Error | None:
    """The account's prepaid metered-CDN balance, spend cap and top-up settings.

     The metered Enterprise-edge tier is prepaid. This is the balance, the customer's own spend ceiling,
    what has been spent this period, and whether auto-top-up is on.

    `worst_case_overshoot_minor` is reported to the customer rather than hidden, and it is the honest
    part of this endpoint. A spend cap cannot be exact: between one usage sample and the cut-off,
    traffic keeps flowing, so the cap is overshot by `peak_bandwidth x poll_interval x rate`. That is
    bounded by a hard egress rate limit at the vendor, not by how often we poll — but it is not zero,
    and a product that promises an exact ceiling it cannot hold is worse than one that states the
    tolerance. Requires `billing.view`.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CdnCredit | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
