from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.visibility_spend import VisibilitySpend
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/visibility",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | VisibilitySpend | None:
    if response.status_code == 200:
        response_200 = VisibilitySpend.from_dict(response.json())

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
) -> Response[Error | VisibilitySpend]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VisibilitySpend]:
    """Staff view of visibility audit volume and spend.

     What has been audited, what it cost Zinn®, what customers were charged, and how much of the estate
    is stale or has never been audited. Requires `platform.seo.manage`.

    Every count is returned with its **population** beside it. `audits_7d: 0` is exactly what a blind
    version of this screen would report, and so is a zero spend — only the combination distinguishes a
    quiet week from a sweep that has stopped running.

    `never_audited` and `stale_over_14d` are separate figures on purpose: a target that has never run is
    a wiring fault and one that is stale is an operational one, and the remedies differ.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilitySpend]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VisibilitySpend | None:
    """Staff view of visibility audit volume and spend.

     What has been audited, what it cost Zinn®, what customers were charged, and how much of the estate
    is stale or has never been audited. Requires `platform.seo.manage`.

    Every count is returned with its **population** beside it. `audits_7d: 0` is exactly what a blind
    version of this screen would report, and so is a zero spend — only the combination distinguishes a
    quiet week from a sweep that has stopped running.

    `never_audited` and `stale_over_14d` are separate figures on purpose: a target that has never run is
    a wiring fault and one that is stale is an operational one, and the remedies differ.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilitySpend
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | VisibilitySpend]:
    """Staff view of visibility audit volume and spend.

     What has been audited, what it cost Zinn®, what customers were charged, and how much of the estate
    is stale or has never been audited. Requires `platform.seo.manage`.

    Every count is returned with its **population** beside it. `audits_7d: 0` is exactly what a blind
    version of this screen would report, and so is a zero spend — only the combination distinguishes a
    quiet week from a sweep that has stopped running.

    `never_audited` and `stale_over_14d` are separate figures on purpose: a target that has never run is
    a wiring fault and one that is stale is an operational one, and the remedies differ.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VisibilitySpend]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | VisibilitySpend | None:
    """Staff view of visibility audit volume and spend.

     What has been audited, what it cost Zinn®, what customers were charged, and how much of the estate
    is stale or has never been audited. Requires `platform.seo.manage`.

    Every count is returned with its **population** beside it. `audits_7d: 0` is exactly what a blind
    version of this screen would report, and so is a zero spend — only the combination distinguishes a
    quiet week from a sweep that has stopped running.

    `never_audited` and `stale_over_14d` are separate figures on purpose: a target that has never run is
    a wiring fault and one that is stale is an operational one, and the remedies differ.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VisibilitySpend
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
